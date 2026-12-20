# Specifica 001: basi del Banco (fascicolo del modello e catena)

**Da**: Nico, 20/12/2026 21:08 (thread «Rifinire il Banco con un controllo anti vibe coding»): non si sistema
l'esistente, si tiene ciò che funziona e si rifà tutta la baracca su basi solide secondo VibeRight, un pezzo validato
alla volta. **Il browser (artifact del Banco) è il cantiere, la frontiera di sviluppo di Nico; la versione installabile
è la definitiva.** Si parte dalle basi: salvataggio e struttura. 21:11: anche NG è un cantiere; lo strumento deve essere
stabile, **slegato da NG, un eseguibile a parte**.
**Controllo che le motiva**: https://claude.ai/artifact/BUsSy8mb15KhtNGvm83DEX (20/12, versione del Banco 1797795130-128d).
**Dove**: `src/archivio/` del programma. Pezzo senza interfaccia: basta il passaporto verde (Nico 17/12), niente demo.

## Problemi che risolve (dal controllo)

1. Le analisi si salvano nel browser (localStorage, IndexedDB): un altro browser o una pulizia le perde, e il
   programma non le vede.
2. Il modello si riconosce dal **nome del file**: rinominato perde le analisi, due file con lo stesso nome se le scambiano.
3. La firma di un'analisi dice da quali dati dipende ma **non con quale versione del calcolo** è stata fatta: un metodo
   migliorato rilegge il risultato vecchio senza dirlo.
4. Errori della cache ingoiati in silenzio (15 punti): il Banco rifà tutto senza avvisare.
5. Lo stato della catena è sparso nella pagina e ricalcolato a tempo (ogni 1,5 s).

## Cosa entra

1. **Fascicolo del modello**: ogni modello aperto nel Banco ha una cartella
   `<cartella dati>/fascicoli/<codice>/` con `fascicolo.json` e una sottocartella `analisi/`. Il **codice è fisso** e nasce
   dall'**impronta del contenuto** (SHA-256 dei byte del file del modello, `bd-` + 12 cifre): rinominare o spostare il file lo ritrova;
   due file diversi con lo stesso nome restano due fascicoli. Il fascicolo ricorda i nomi con cui il modello è stato
   aperto, triangoli, misure, quando.
2. **Analisi firmate**: ogni risultato (scheletro dalle foto, pattern, margini, zone, pezzi, strati…) è un file
   `analisi/<voce>.json` con: voce, **versione del calcolo**, parametri, firme degli ingressi, firma propria, quando,
   dati. Firma = SHA-256 di voce + versione + parametri + firme degli ingressi. Un dato si calcola una volta e si
   rilegge finché la firma torna (regola di Nico 20/12 05:07).
3. **Catena dichiarata**: un solo elenco dice per ogni voce da quali voci dipende e se ha un cancello
   (es. «strati» dopo «✓ Approva il manichino»). Lo stato di ogni voce si **ricava** dal fascicolo con una funzione pura:
   `fatto`, `da rifare` (firma non torna: ingresso cambiato o calcolo aggiornato), `cancello` (manca un'approvazione),
   `manca`. Un ritocco a monte rende «da rifare» tutto ciò che sta a valle, senza toccare i file: si vede dalle firme.
4. **Approvazioni (cancelli)** nel fascicolo, ognuna con la firma di ciò che approva: se l'approvato cambia,
   l'approvazione decade da sola (come oggi lo scheletro che torna «bozza»).
5. **Registro** `registro.jsonl` per fascicolo: ogni salvataggio, approvazione e ritocco, solo in aggiunta. Serve a
   rendere replicabile il processo misto (Nico 20/12 20:31).
6. **Scrive solo il programma**: la pagina chiama azioni `banco.*`; nessun salvataggio nella pagina.
7. **Ponte col cantiere**: import ed export del `.banco.json` del Banco nel browser (formato `banco-analisi/1`, voci
   `zone/1` e `pezzi/1`), così il lavoro fatto nel cantiere entra nel definitivo e viceversa. Le voci importate
   prendono la versione di calcolo «cantiere» e restano valide finché la versione definitiva di quella voce non esiste.
8. **Errori con codice fisso** (base comune BC-0001…, Banco BD-0009/0011/0013 in `src/archivio/errori.ts`), mai ingoiati: fascicolo illeggibile, analisi rotta, impronta che non torna, voce
   sconosciuta, cancello chiuso.

## Azioni

| Azione | Cosa fa |
|---|---|
| `banco.apri` | file del modello → fascicolo (lo crea se nuovo), con lo stato della catena |
| `banco.elenco` | i fascicoli: nome, codice, ultima apertura, quante voci fatte |
| `banco.leggi` | una voce del fascicolo, con stato e firma |
| `banco.salva` | scrive una voce (dati + versione + parametri); la firma la calcola il server dagli ingressi |
| `banco.catena` | lo stato di ogni voce (fatto, da rifare, cancello, manca) |
| `banco.approva` | apre un cancello sulla firma attuale di ciò che approva |
| `banco.importa` / `esporta` | ponte col `.banco.json` del cantiere |

## Fuori da questo lavoro

- Le singole voci (scheletro, pattern…): ognuna arriva dopo, come pezzo rifinito a sé, con la sua versione di calcolo.
- L'interfaccia: arriva pezzo per pezzo sopra queste basi.
- Il riconoscitore (PRG-0009) che scrive direttamente nel fascicolo: dopo.

## Fatto quando

- Prove sul vero: apri lo stesso file con due nomi → un fascicolo; due file diversi con lo stesso nome → due;
  ingresso cambiato → valle «da rifare»; versione del calcolo cambiata → «da rifare»; approvazione decade al ritocco;
  fascicolo rotto → errore col codice, niente perso; import/export del `.banco.json` di Bryvora andata e ritorno.
- Passaporto verde (13 voci), file sotto le 400 righe, funzioni pure per firme e catena.
