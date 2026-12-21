# Specifica 001 · Visualizzatore di movimenti, espressioni ed effetti

**Richiesta** (Nico 21/12/2026 22:02): area dedicata a movimenti ed effetti grafici, programma installabile separato
sulla base comune, per ora solo visualizzatore; libreria e impostazione «browser» riprese dal banco di scultura.

## Cosa deve fare

1. Una finestra sola, tavoli in schede (base comune); le schede si riaprono all'avvio.
2. Libreria in sola lettura: libreria dei modelli su D:, radici in più dalle impostazioni, effetti d'esempio.
3. Tavolo con elementi (modelli ed effetti), cartellino (cosa guardare, domanda), nota per elemento.
4. Animazioni dei glb per modello e per tutti, un orologio per tavolo, barra del tempo, fotogrammi, velocità.
5. Espressioni dai morph target (correttive escluse), fisse o «respira».
6. Effetti effetto-ng/1 con cursori.
7. Porta di Claude con `set.apri` e foto.

## Prove

`test/tavolo.test.ts`, `test/libreria.test.ts`, `test/effetti.test.ts`, `test/porta.test.ts`: caso normale, limite,
errore per ogni pezzo del programma. La pagina si prova a schermo (pc2 e pagina con ponte finto).
