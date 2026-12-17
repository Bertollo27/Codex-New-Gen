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
`leggi(filtro)` (persona e ruolo, generi, dal/al in minuti, annullati, limite; i più recenti prima), `leggeri(filtro con persona)` (stessi fatti senza dati né luogo, per scorrerne tanti) e `fatti(codici)` (interi, in una lettura), `impara`,
`conosce`, `conosciuti` (anche solo quelli in cui c'entra un'altra persona: la lettura per coppia delle relazioni), `confine()` e `conosciutiFino(persona, con, confine)` (la stessa lettura limitata ai fatti di prima, per chi tiene in memoria quelli nuovi), `ascoltaImparati(chi, fn)` (chi viene a sapere un fatto dopo), `annulla`, `conti`, `errori`, `chiudi`. Forme in `forme/fatti.ts`. Codici fissi `FT-1`,
`FT-2`… in ordine di scrittura. Un ascoltatore che sbaglia non ferma gli altri né chi scrive: l'errore resta in
`errori()`.

## Misure (banco a 500 PNG, 25 fatti ogni 15 minuti, sotto carico)

| Dove | Versione | Scatto p95 | Giorno | Mese |
|---|---|---|---|---|
| container | prima (PR 152) | 4,6 ms | 356 ms | 10,7 s |
| pc2, SSD | prima (PR 152) | 11,4 ms | 1037 ms (rosso) | 31,1 s (rosso), picchi fino a 1,4 s |
| container | ottimizzata | 3,4 ms | 228 ms | 6,8 s |

Il costo è nelle scritture su disco. Ottimizzazione 1 (17/12): chi conosce un fatto perché c'era sta nella riga della
persona (`sa`), non in una seconda tabella; le persone del fatto stanno anche nella riga del fatto (si legge senza
seconda ricerca); i punti di controllo del WAL ogni 4000 pagine. Scritture dimezzate, stesso comportamento (stessa
impronta sul banco). Restano possibili: fatti lievi che sbiadiscono e si riassumono, conoscenze di massa.

Ottimizzazione 2 (17/12, misure del Collaudo sul pc2 col «paese» da solo, 500 PNG per 30 giorni): con lo scarico del
WAL ogni 4000 pagine arrivavano raffiche di giorni da 1,3 a 3,3 s (giorni 21-27) e lo stesso giro oscillava fra 11 e
21 s al mese; ogni 1000 pagine (quello di base di SQLite) le raffiche spariscono (massimo dello scatto 142 ms, mese
16,3 s); a ogni scrittura il mese sale a 29,7 s. Di base ora 1000 pagine, con il WAL tenuto sotto i 6 MB. Il WAL di
16,6 MB visto sul pc2 era la sua dimensione massima, che SQLite non accorcia da solo: nessun lettore bloccato. Resta da
guardare la crescita del giorno con la storia (sul pc2 da 225 a 680 ms in un mese).

Ottimizzazione 3 (17/12, giro «tutto insieme» del Collaudo sul pc2: il paese passava da 154 a 509 ms al giorno). Causa:
ogni fatto aggiunge righe per persona sparse in tutto l'indice per persona, quindi ogni scrittura sporca pagine diverse
e il checkpoint del WAL (con la sua attesa del disco) riscrive pagine sempre più sparpagliate man mano che l'archivio
cresce (con la scrittura sul disco spenta, solo per prova, la crescita spariva). Ora le righe per persona entrano in
una tabella piccola di «nuove» e ogni `TRAVASO` righe (8192, circa un giorno di un paese da 500) passano all'archivio
in un colpo solo, ordinate per persona e tempo; le letture guardano tutte e due insieme. API e impronta del giro
invariate. Container, paese da solo: 3,8 → 2,0 s al mese, giorno 51→145 diventa 56→74 ms; giro intero: paese 4,4 →
2,5 s, mese 16,2 → 14,0 s.

## Fatti lievi sbiaditi: si riassumono

Deciso da Nico il 17/12/2026 (card «Cosa facciamo dei fatti lievi già sbiaditi nel giornale?», risposta
«Riassumerli»). `riassumi(prima, salvo)` toglie i fatti lievi scritti prima di `prima` (di solito un mese fa) e per
ogni persona lascia un conteggio per mese, genere e ruolo, che si legge con `riassunti(persona, dalMese)`. Restano
sempre i fatti del master e i generi in `salvo` (quelli che nel catalogo non sbiadiscono). Gli annullati lievi si
tolgono senza conteggio. Dopo il riassunto l'Annulla di quei fatti non c'è più. I codici `FT-` non si riusano. Sul
banco il riassunto gira una volta al giorno: a 500 PNG il file smette di crescere dopo il primo mese.

Per un motore che deve scegliere lui (le relazioni: un fatto resta finché qualcuno che lo sa lo ricorda, e un
rancoroso ricorda i torti per sempre) c'è `riassumiFatti(codici)`, con gli stessi conteggi; aiuti `vecchi(generi,
prima, limite, dal)` per i candidati e `chiSa(fatto)` per chi lo sa. Se nel giro «tutto insieme» si chiama anche
`riassumi(prima, salvo)`, nei `salvo` vanno i generi delle relazioni (`insulto`, `minaccia`, `imbroglio`…), altrimenti i
torti dei rancorosi si perdono: le relazioni li riassumono da sole con `riassumiSbiaditi`.
