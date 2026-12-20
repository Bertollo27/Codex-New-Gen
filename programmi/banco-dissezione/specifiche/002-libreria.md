# Specifica 002: libreria dei modelli (incamerare)

**Da**: Nico, 20/12/2026 21:24: «quando un modello viene inserito nel programma e ciclato tramite le analisi si vada a
incamerare nella libreria del programma: viene spostato dalla cartella di origine per poi essere catalogato attraverso
il processo del programma e ricollocato nell'archivio unificato dei modelli processati».

## Cosa entra

1. **Incamerare**: «Porta un modello nella libreria…» sposta il file dentro il suo fascicolo
   (`<dati>/fascicoli/bd-…/modello/`). Con lui vanno i **compagni** (buffer e trame di un `.gltf`; `.mtl` e trame di
   un `.obj`, solo se stanno sotto la sua cartella) e il suo **`.banco.json` del cantiere**, che finisce in
   `cantiere/` e le cui analisi entrano subito nel fascicolo.
2. **Spostamento sicuro**: prima si copia tutto, si controlla l'impronta di ogni copia, e solo se tutto è uguale si
   tolgono gli originali. Se una copia non riesce non si sposta nulla (BD-0014).
3. **Doppioni**: un file con lo stesso contenuto di un modello già in libreria non si sposta; il suo nome si
   aggiunge al fascicolo e Nico lo vede scritto.
4. **Restituisci**: rimette modello e compagni dov'erano; le analisi restano nel fascicolo e si ritrovano se il modello
   rientra. Se al posto d'origine c'è già un file, non sovrascrive (BD-0015).
5. La libreria è unica e ordinata per codice; il **ricollocamento per categoria** (catalogo) arriva con la fase
   Catalogo, quando Nico la valida nel cantiere.

## Fatto quando

Prove sul disco vero: glb spostato e identico; gltf e obj coi compagni; `.banco.json` importato; doppione lasciato al
suo posto; restituisci e rientro con le analisi; errori di formato, file assente, gltf rotto, restituzione bloccata.
