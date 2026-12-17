# Indietro e Annulla comuni

> Quando leggerla: quando si tocca la navigazione fra le schermate, un tasto rapido o il registro con Annulla.

Deciso da Nico il 17/12/2026 (thread «Ridisegnare le bolle aperte in anteprima estesa», demo «Foglie funzionali al
tavolo»): due tasti rapidi comuni a tutto NG, diversi fra loro, con i due pulsanti in alto a destra.

| Tasto | Pulsante | Cosa fa |
|---|---|---|
| ⌫ | ← Indietro | torna alla schermata di prima; **non annulla nessuna azione** |
| Maiusc+⌫ | ↶ Annulla | annulla l'ultima azione ancora attiva e **riporta alla schermata da cui era partita**, anche se nel frattempo sei andato altrove |

- I tasti **non scattano mentre si scrive** in un campo (`scrivendo` del kit).
- Indietro: la cornice (`client/src/App.tsx`) tiene la pila delle schermate visitate (al massimo 50); ogni passaggio
  di schermata (telecomando, Ctrl+K, bolle, Bacheca, «mostra») ci entra, il ritorno no.
- Annulla è quello del server, l'unico giudice: il registro del nucleo (`mondo_registro`, migrazione 006). Ogni azione
  vera porta con sé la schermata aperta (`dove`, da `client/src/server.ts`); `eseguiDa` la scrive sulle righe del
  registro nate durante l'azione. `motore.annulla.ultima` prende l'ultima riga attiva che non sia a sua volta un
  Annulla, la annulla con `motore.annulla` (che non passa sopra cambi più recenti) e risponde con la schermata.
  Niente da annullare = errore `NG-0005`.
- Le azioni ancora simulate non passano dal registro: le annulla la loro pagina, finché non entrano nel back.
- Nell'editor del Luogo eliminare è solo **Canc**: ⌫ è Indietro ovunque.

Prove: `test/nucleo.test.ts` («Maiusc+⌫…»).
