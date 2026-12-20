# Compiti: basi del Banco definitivo

1. **Firme e catena, funzioni pure** (`src/archivio/firme.ts`, `catena.ts`): firma di una voce,
   stato della catena da un fascicolo letto. Finito quando: prove di ingresso cambiato, versione cambiata, cancello.
2. **Fascicolo su disco** (`src/archivio/fascicolo.ts`): impronta, cartella, lettura/scrittura atomica (file temporaneo +
   rinomina), registro in aggiunta, errori con codice. Finito quando: prove dei nomi e del fascicolo rotto.
3. **Azioni `banco.*`** in `src/archivio/azioni.ts`, con la convalida di ogni dato in ingresso. Finito quando: prova
   di contratto per ogni azione (caso normale, limite, errore).
4. **Ponte `.banco.json`** (`src/archivio/ponte.ts`): import ed export `banco-analisi/1`. Finito quando: Bryvora andata e ritorno
   identica.
5. **Scheda** `schede/archivio.md`: cosa fa, perché, decisioni.
