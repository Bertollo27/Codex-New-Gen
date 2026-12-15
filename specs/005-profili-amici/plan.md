# Piano: Profili dei giocatori e amici

**Cartella**: `specs/005-profili-amici` | **Data**: 15/12/2026 | **Specifica**: [spec.md](spec.md)

- Nessuna dipendenza e nessuna migrazione nuova: tutto nella rubrica di `server/accoglienza/rubrica.ts` (amicizie, indice delle partite, presentazione) e nel registro `registro.jsonl`.
- `server/accoglienza/partecipanti.ts`: lega/slega ricevono la campagna per nome e tengono l'indice e il registro.
- `server/accoglienza/porta.ts`: azioni del giocatore nuove; `sessione.stato` dice anche la porta.
- Costituzione: III (il server decide chi vede cosa), IV (niente rete fra PC, niente campagne pubbliche: vision).
- Prove: `test/profili.test.ts`.
