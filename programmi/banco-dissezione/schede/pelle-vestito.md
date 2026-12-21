# Scheda: pelle e vestito dal riconoscitore

**Cosa fa.** All'apertura di un modello fa le foto per il riconoscitore a zone (programma residente sul PC), gli chiede
il lavoro e, quando risponde, mette nel Colore le zone di pelle, vestito e «da decidere». Mette anche i pezzi del
cantiere come «Pezzo N» da taggare. Specifica 009.

**Come è fatto.** `src/officina/officina.ts` (lavoro «foto-zone»: foto a colori e a numeri di faccia);
`src/riconoscitore/lavoro.ts` (Node: foto nel fascicolo, richiesta HTTP, controllo e salvataggio della risposta,
giro `pelleVestito`); `src/programma/principale.ts` (porta `banco:pelle-vestito`); `src/colore/riconoscitore.ts`
(funzioni pure: riempimento dei non visti, zone proposte); `src/pagina/riconoscitore.ts` (giro della pagina, riga di
stato, «Riprova»); `PannelloColore.applica` mette le zone e ricorda l'automatismo.

**Formati.** Cartella del lavoro e voce zone/1: come nel LEGGIMI del riconoscitore (PRG-0009), con `chiave` = codice
del fascicolo e `banco` = percorso della risposta. Voce del fascicolo «zone» (versione `ric-<versione>`), zone del
Colore con `applicate` facoltativo (es. «riconoscitore:<impronta>», «pezzi»).

**Misure (21/12/2026, container, senza scheda video).** Orco (23 mila triangoli): foto 2,9 s; numeri di faccia giusti
in tutte le 8 viste (fondo bianco e numero 0 coincidono pixel per pixel). Aurencast (3,1 milioni di triangoli): foto
44 s col processore al posto della scheda video (sul pc2 molto meno), 37 MB di foto; zone nel Colore 11 s dopo la
risposta, riaprendo non si rimettono.

**Limiti.** Come nel cantiere i non visti si riempiono per 12 giri: un triangolo più lontano di 12 anelli da ogni
triangolo visto (dentro le pieghe, sotto le piastre) resta senza zona. Il riconoscitore vero non gira nel container: la prova nella finestra usa un riconoscitore finto. Il primo
lavoro vero si guarda sul pc2. Quando le famiglie dei pattern sono accese coprono le zone: per vederle, «👁 Famiglie»
spento.

**Prove.** `test/riconoscitore.test.ts` (9) e `prove/riconoscitore-finestra.cjs`.
