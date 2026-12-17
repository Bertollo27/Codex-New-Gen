# Flusso del capannone

Un motore attraversa il capannone in quest'ordine; chi opera tra parentesi.

1. **Regole decise** (Nico, in chat o nel Doc «Regole NG»): senza regole decise non si scrive codice.
2. **Scrittura nel back** (thread del motore, ramo `cantiere/capannone-<motore>`): `motori/<motore>/` + `SCHEDA.md`.
3. **Cancello test** (prove singole in `test/`, su GitHub a ogni push).
4. **Cancello funzionamento** (banco, sonde di correttezza su scenari da 50 e 500 PNG, un anno di gioco).
5. **Cancello misura** (banco sul pc2, reparto Collaudo: tempi e memoria contro `banco/obiettivi.json`).
6. **Cancello ottimizzazione** (thread del motore: si torna al 5 finché non è verde).
7. **Filtro** (PR al core: Passaporto + Approvazione del core con il rapporto del banco come demo; conferma di Nico).
8. **Sorveglianza** (giro notturno del Collaudo sul motore ormai nel core).
