# Scheda: catalogo della Bottega

| Voce | Valore |
|---|---|
| Cosa fa | Tiene gli stili validati (pacchetti `bottega-stile/1`), li fa entrare dalla porta, li toglie e rimette, tiene le versioni e i profili a matrioska |
| File | `src/catalogo/{catalogo,pacchetto,profili,storico,azioni,errori}.ts`, `src/forme/stile.ts` |
| Dati | `<dati>/catalogo.json`, `stili/STL-nnnn/vN/`, `profili/STL-nnnn.json`, `in-arrivo/`, `registro.jsonl`, `storico/<file>/0000nn.json` (ultime 20) e `storico/ordine.json` |
| Azioni | `bottega.elenco`, `bottega.inArrivo`, `bottega.aggiungi`, `bottega.togli`, `bottega.rimetti`, `bottega.versione`, `bottega.risolvi`, `bottega.salvaProfilo`, `bottega.cancellaProfilo`, `bottega.annullabili`, `bottega.annulla`, `bottega.ripetibili`, `bottega.ripeti` |
| Errori | BP-0002 … BP-0014 della Bottega; BC-0001 (dato non valido), BC-0009 (azione sconosciuta), BC-0010…0012 (copia), BC-0013 (niente da annullare) della base comune |
| Prove | `test/catalogo.test.ts`, `test/profili.test.ts`, `test/storico.test.ts` + quelle della base comune; nella finestra `prove/annulla-finestra.cjs` |
| Limiti noti | le immagini d'esempio si rileggono a ogni apertura della scheda |
