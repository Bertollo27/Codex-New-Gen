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

I tempi sono in `TEMPI` e li controlla `test/attesa.test.ts` (core).
