# Il core di NG e come si cambia

Deciso da Nico il 15/12/2026 (regole A44, A45, M29 del Doc «Regole NG»).

## Cos'è il core

Il core è il back già approvato: quello che c'è in `core.json`, cioè `server/`, `condiviso/`, le prove del back in
`test/` (tranne quelle delle simulazioni elencate in `fuori_dal_core`), la guardia in `.github/` e `core.json` stesso.

Tutto il resto è libero: pagine, simulazioni (`client/src/simulazioni/`), `strumenti/`, `docs/`, `specs/`,
`installazione/`. Lì i thread uniscono da soli le PR quando le prove passano.

Il codice in prova **usa** il core, cioè chiama le sue azioni dal catalogo e legge i suoi dati, ma non lo modifica.

## Il lucchetto

- La **Guardia del core** (`.github/guardia-core.ts`) gira a ogni PR e a ogni commento e scrive lo stato «Guardia
  del core» sull'ultimo commit.
- Se la PR non tocca il core, passa subito.
- Se la tocca, passa solo quando sotto la PR c'è un commento di Nico **scritto a mano su GitHub** (dal sito o
  dall'app del telefono) con le parole **«approvo il core»**, arrivato **dopo l'ultimo cambiamento** della PR. I
  commenti scritti dai thread portano il segno della loro app e non contano. Se dopo il sì arrivano altri commit,
  serve un sì nuovo.
- **Mai mescolare**: una PR che tocca il core e cambia anche file in `client/src/simulazioni/` viene bloccata. Si
  può solo cancellare la simulazione quando il suo processo entra nel back.
- La regola del ramo `main` su GitHub («Proteggi il core») rende obbligatorio lo stato, per tutti, amministratori
  compresi. Flusso e script girano sempre dal ramo `main` (`pull_request_target`), quindi una PR non può cambiare la
  guardia che la giudica.
- I thread non cambiano mai la regola del ramo, la guardia o `core.json` senza il sì di Nico.

## Richiesta di modifica al core

Una richiesta di modifica al core non si rifiuta mai. Segue tre passi:

1. **Demo**: il cambiamento funziona in prova (pagina, simulazione o pagina-demo), così Nico lo vede all'opera.
2. **Analisi**, scritta nella descrizione della PR, con quattro voci:
   - **perché** conviene;
   - **cosa tocca** del core (file, azioni, dati, migrazioni);
   - **rischi** e come si torna indietro;
   - **alternative** considerate, compresa quella di non cambiarlo.
3. **PR al core**, separata da ogni modifica in prova, con le prove che passano. Il thread manda a Nico il link alla
   PR e alla demo, e la PR si unisce solo dopo il suo commento «approvo il core».

Anche il passaggio di una pagina approvata nel back (metodo, `docs/metodo.md`) tocca il core: l'approvazione della
pagina è la demo, la PR porta l'analisi e aspetta il commento.

## Cambiare i confini

Aggiungere o togliere percorsi da `core.json` è una modifica al core: segue la stessa procedura.
