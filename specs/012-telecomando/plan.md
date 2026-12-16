# Piano: Telecomando di navigazione

- **Pagine** (`client/src/telecomando/`): `Telecomando.tsx` (colonna, cilindri, fasce, scorciatoie), `Orologio.tsx`
  (digitale e analogico, proposta, conferma), `BarraStato.tsx`, `Giocatori.tsx`, `Pannello.tsx` (pannello libero
  riusabile). Sostituiscono la navigazione di `Sigillo.tsx`, che si toglie; il ⚙ passa in testa al telecomando.
- **Azioni**: l'albero viene da `navigazione.leggi` e la pagina da `pagina.leggi` (simulazioni esistenti); l'ora dal
  **motore del tempo vero** (`tempo.orologi`, `tempo.anteprima`, `tempo.scorri`); il fuoco da `fuoco.metti`.
  Nuova simulazione `tavolo.giocatori` (`client/src/simulazioni/giocatori.ts`): giocatori connessi con PG, PF,
  connessione e richieste. Il back vero arriva quando i telefoni porteranno PF e richieste.
- **Ricordi del dispositivo** (posizione e modo dei pannelli) nel `localStorage`, come la schermata aperta.
- Niente core: nessun file di `server/`, `condiviso/`, `test/` del core. Prova in `test/simulazioni.test.ts`.
