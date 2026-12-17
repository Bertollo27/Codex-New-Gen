# Sigillo d'attesa e tempi di risposta

Deciso da Nico il 16/12/2026 (demo: https://claude.ai/artifact/P6rbBQwaYHoq1tpdq64jDU).

- **Ogni clic risponde subito**: ogni bottone cambia aspetto entro 0,1 s (`button:active` in `stile.css`), anche se
  il lavoro dura di più. Vuol dire «ricevuto».
- **Azioni normali** entro 0,2 s sul telefono minimo del profilo.
- **Caricamenti lunghi** (anteprime di asset, mappe, sezioni) sono ammessi, ma dopo **0,6 s** compare il **sigillo
  d'attesa**: anello d'oro che gira, riempimento rosso = avanzamento, numerino = posto in coda (↓ = sta già caricando).

## Come si usa

- Una sola coda per tutto il programma: `client/src/attesa.ts`. Ogni `azione()` di `server.ts` ci passa da sola.
- Un pezzo che carica dà il suo id: `azione('…', dati, { attesa: 'mappa-porto' })` e nel pezzo (posizione relativa)
  `<Attesa id="mappa-porto" />`. Chi conosce l'avanzamento lo dice con `avanza(id, 0-1)`.
- Le attese senza pezzo si vedono nel sigillo generale della testata, col numero di richieste che aspettano.

## Perché non pesa

Gira solo l'anello (trasformazione, niente ridisegno), il riempimento è un colore; solo i pezzi a schermo hanno il
sigillo; al massimo 5 aggiornamenti al secondo; fermo con «meno animazioni». Oltre 8 sigilli in un riquadro se ne
mostra uno solo col totale: si costruisce con la prima pagina che ne ha tanti.

## Soglie d'avviso e registro delle lentezze

Deciso da Nico il 17/12/2026 (pezzo senza interfaccia nuova: niente demo). Ogni attesa ha un tipo con la sua soglia
(`SOGLIE_AVVISO_MS` in `server/nucleo/lentezze.ts`): **azione 2 s**, **anteprima 5 s**, **grosso 20 s**.
`azione('…', dati, { tipo: 'grosso' })` sceglie il tipo; di base è `azione`.

- Oltre la soglia il sigillo diventa **ambra** («Sta rallentando»): avviso leggero, non blocca niente.
- Quando un'attesa lenta finisce, la pagina la manda al server (`lentezza.segna`) con cosa, tipo, durata e
  dispositivo (pc o telefono). Sotto soglia non si scrive niente.
- Il registro è `dati/registro/lentezze.jsonl`, una riga per attesa lenta (forma in
  `condiviso/schemi/lentezza.schema.json`, tipi in `condiviso/attesa.ts`, errore `NG-0004`). Tiene 30 giorni e al
  massimo 5000 righe; una riga rovinata si salta.
- `lentezza.classifica` dà i pezzi più lenti (volte × mediana) con mediana, massimo e ultima volta: è la prima misura
  di velocità del programma e il punto di partenza del mestiere «migliora». `lentezza.soglie` dà le soglie alle pagine.
- Le soglie sono una prima stima: si ritoccano quando il registro avrà numeri veri.

I tempi sono in `TEMPI` e le soglie in `SOGLIE_AVVISO_MS`; li controllano `test/attesa.test.ts` e
`test/lentezze.test.ts` (core).
