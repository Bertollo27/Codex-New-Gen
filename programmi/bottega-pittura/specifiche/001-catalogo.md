# Specifica 001: catalogo degli stili e profili a matrioska

**Da**: Nico, 20/12/2026 21:36: «vorrei un luogo dove dopo aver validato gli stili li posso aggiungere o togliere.
poi sempre lì parleremo di strumenti dedicati a dipingere a mano con i nostri stili». Card del 20/12 21:49: programma a
sé come il Banco. 21:50: «usa però la stessa base comune del banco in modo che i due siano fondibili».
Demo della proposta: https://claude.ai/artifact/NYLDRzWA3snpusd3ERPLTx

## Il pacchetto di stile (`bottega-stile/1`)

Una cartella con `stile.json`, `ricetta/` (gli script congelati com'erano al sì di Nico) ed `esempi/` (le immagini su
cui ha deciso). `stile.json` dice: codice `STL-nnnn`, nome, versione (intero da 1), **decisione** (chi, quando, frase,
dove), cosa produce (`disegno` da un angolo o `texture` + scena), la ricetta (comando e file), i **blocchi** di
impostazioni con le voci (codice fisso, nome, base, min, max, passo, valore «spento» facoltativo), i profili
predefiniti, il profilo iniziale, gli esempi e i requisiti (testo e minuti previsti).

## Cosa entra

1. **Porta** («Aggiungi»): il pacchetto si controlla tutto prima di entrare. Senza decisione non entra (BP-0003);
   file mancanti o fuori dalla cartella (BP-0004); formato, codici, limiti o profili incoerenti (BP-0002, BP-0009).
   Entra **copiato** in `stili/STL-nnnn/vN/` file per file con controllo (copia della base comune, BC-0011 se non torna); l'originale resta.
2. **Versioni**: lo stesso pacchetto due volte non fa nulla; stessa versione con contenuto diverso è un errore
   (BP-0005); una versione più vecchia di quella in bottega non entra (BP-0006). La versione nuova va in uso, le
   vecchie restano e si può tornare indietro.
3. **Togli / Rimetti**: cambia solo lo stato nel catalogo; nulla si cancella.
4. **In arrivo**: la cartella `in-arrivo/` dove i laboratori lasciano i pacchetti; la Bottega dice per ognuno se è
   nuovo, una versione nuova, già in bottega o non valido (col motivo), senza spostare nulla.
5. **Matrioska**: `risolvi` porta la scelta della pagina (profilo dello stile, profilo per blocco, ritocchi per voce) ai
   valori finali controllati, e dice quali voci sono ritoccate. «Valori di base» e «Spento» ci sono sempre.
   I **profili salvati** sono pieni (non dipendono da altri profili) e non possono usare i nomi predefiniti (BP-0010);
   cancellarne uno lascia i valori nel registro.
6. **Registro**: ogni aggiunta, cambio di stato e profilo salvato o cancellato è una riga in `registro.jsonl`.

## Fuori da questa specifica

- Applicare uno stile a un modello (lavori firmati con stile, versione, valori e codice del modello `bd-…` uguale a
  quello del Banco, mai ricalcolati): specifica 004.
- Schede come un browser: specifica 003.
- Salvataggi e annulla: specifica 002.
- Pennelli a mano: più avanti, qui.

## Fatto quando

Prove sul disco vero: entrata, doppione, contenuto diverso, versione nuova e vecchia, togli e rimetti, decisione
mancante, pacchetti rotti, in arrivo, esempi, azioni con dati sbagliati, catalogo rotto; matrioska con profilo
iniziale, Spento, profilo per blocco, ritocchi, errori, profili salvati e cancellati.
