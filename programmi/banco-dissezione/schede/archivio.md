# Scheda: archivio dei fascicoli

**Cosa fa.** Tiene per ogni modello un fascicolo sul disco (`<dati>/fascicoli/bd-…/`): `fascicolo.json` (impronta,
nomi visti, voci, approvazioni), `analisi/<voce>.json` (i risultati), `registro.jsonl` (ogni salvataggio e
approvazione, solo in aggiunta). Ricava lo stato della catena (fatto, da rifare, cancello, manca) dal fascicolo.

**Perché.** Il controllo del 20/12 (https://claude.ai/artifact/BUsSy8mb15KhtNGvm83DEX) ha trovato nel cantiere analisi
perse col browser, modelli riconosciuti dal nome, firme senza versione del calcolo ed errori ingoiati.

**Decisioni.**
- Codice `bd-` + 12 cifre dello SHA-256 dei byte del file: rinominare non cambia nulla; un altro file è un altro fascicolo.
- La firma di una voce copre voce, versione del calcolo, parametri, firme degli ingressi e impronta dei dati: anche
  un ritocco a mano riapre i passi a valle (come lo scheletro che torna «bozza» nel cantiere).
- Le approvazioni (cancelli) valgono sulla firma approvata: cambiata quella, decadono da sole.
- La catena è un file di configurazione (`src/archivio/catena.json`), non codice.
- Scritture atomiche (file temporaneo + rinomina): un'interruzione non lascia file a metà.
- Le voci importate dal cantiere hanno versione «cantiere»; quando una voce avrà la sua versione definitiva nel
  catena.json, quelle importate diventano «da rifare».
- L'impronta la calcola il programma leggendo il file; la pagina riceve i byte già letti e non tocca il disco.
- Il modello vive dentro il fascicolo (`modello/`), spostato dalla cartella d'origine (specifica 002).
