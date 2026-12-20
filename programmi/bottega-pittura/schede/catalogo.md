# Scheda: catalogo della Bottega

| Voce | Valore |
|---|---|
| Cosa fa | Tiene gli stili validati (pacchetti `bottega-stile/1`), li fa entrare dalla porta, li toglie e rimette, tiene le versioni e i profili a matrioska |
| File | `src/catalogo/{catalogo,pacchetto,profili,azioni,errori,base}.ts`, `src/forme/stile.ts` |
| Dati | `<dati>/catalogo.json`, `stili/STL-nnnn/vN/`, `profili/STL-nnnn.json`, `in-arrivo/`, `registro.jsonl` |
| Azioni | `bottega.elenco`, `bottega.inArrivo`, `bottega.aggiungi`, `bottega.togli`, `bottega.rimetti`, `bottega.versione`, `bottega.risolvi`, `bottega.salvaProfilo`, `bottega.cancellaProfilo` |
| Errori | BP-0001 … BP-0014 |
| Prove | `test/catalogo.test.ts`, `test/profili.test.ts` (16) |
| Limiti noti | la copia con verifica e la classe d'errore sono provvisorie finché la base comune del Banco non è unita; le immagini d'esempio si rileggono a ogni apertura della scheda |
