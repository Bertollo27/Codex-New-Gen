# Il core di NG e come si cambia

Deciso da Nico il 15/12/2026 (regole A44, A45, M29 del Doc «Regole NG»; conferma in chat invece del commento, Nico 15/12 18:22).

## Cos'è il core

Il core è il back già approvato: quello che c'è in `core.json`, cioè `server/`, `condiviso/`, le prove del back in
`test/` (tranne quelle delle simulazioni elencate in `fuori_dal_core`), la guardia in `.github/` e `core.json` stesso.

Tutto il resto è libero: pagine, simulazioni (`client/src/simulazioni/`), `strumenti/`, `docs/`, `specs/`,
`installazione/`. Lì i thread uniscono da soli le PR quando le prove passano.

Il codice in prova **usa** il core, cioè chiama le sue azioni dal catalogo e legge i suoi dati, ma non lo modifica.

## Il lucchetto

- La **Guardia del core** (`.github/guardia-core.ts`) gira a ogni PR e a ogni modifica della sua descrizione, e scrive
  lo stato «Guardia del core» sull'ultimo commit. La regola del ramo `main` lo rende obbligatorio per tutti.
- Se la PR non tocca il core, passa subito.
- Se lo tocca, passa solo quando la descrizione ha il riquadro **«Approvazione del core»** completo (modello sotto),
  scritto dal thread **dopo** la conferma di Nico in chat. La **Versione** è il commit che Nico ha approvato: se dopo
  arriva un altro commit, la PR torna bloccata finché Nico non riconferma.
- Passa anche solo col riquadro **«Passaporto»** verde (13 controlli anti vibe coding di VibeRight, Nico 17/12):
  modello e debito di prima in `docs/schede/passaporto.md`.
- **Mai mescolare**: una PR che tocca il core e cambia anche file in `client/src/simulazioni/` viene bloccata. Si
  può solo cancellare la simulazione quando il suo processo entra nel back.
- **Riallineamento** (17/12/2026): un file del core identico a quello di `main` non è una modifica nuova (è core già
  approvato che arriva su un ramo di distretto o cantiere): la guardia lo lascia passare senza riquadro.
- Lo script della guardia e `core.json` si prendono sempre dal ramo `main`, quindi una PR non può spostare i confini
  né cambiare il giudizio. Cambiare il flusso stesso in `.github/` è una modifica al core.
- La guardia non può verificare da sola la conferma, che vive in chat: ferma le modifiche fatte per sbaglio o saltando
  un passo. Scrivere il riquadro senza la conferma di Nico è vietato. Nessun thread tocca la guardia, la regola del
  ramo o `core.json` senza quella conferma.

## Richiesta di modifica al core

Una richiesta di modifica al core non si rifiuta mai. Segue quattro passi:

1. **Demo**: il cambiamento funziona in prova (pagina, simulazione o pagina-demo), così Nico lo vede all'opera.
2. **Analisi**: perché conviene, cosa tocca del core (file, azioni, dati, migrazioni), rischi e come si torna
   indietro, alternative considerate (compresa quella di non cambiarlo).
3. **Passaporto**: le prove (`test/passaporto.test.ts` e le altre) sono verdi e il riquadro «Passaporto» è scritto.
4. **Conferma in chat**: il thread manda a Nico demo, analisi e il link alla PR (già con le prove che passano) e una
   card di conferma «Approvi la modifica al core …?». Solo dopo il suo sì scrive il riquadro con la versione
   approvata e unisce la PR.

Anche il passaggio di una pagina approvata nel back (`docs/metodo.md`) tocca il core: l'approvazione della pagina è
la demo, la PR porta l'analisi e aspetta la conferma.

### Modello del riquadro, nella descrizione della PR

```
## Approvazione del core

- **Demo**: link alla demo o alla pagina in prova
- **Perché**: …
- **Cosa tocca**: …
- **Rischi**: …
- **Alternative**: …
- **Conferma**: riferimento alla conferma di Nico in chat (card, data e ora)
- **Versione**: i primi 7 segni del commit approvato
```

## Cambiare i confini

Aggiungere o togliere percorsi da `core.json` è una modifica al core: segue la stessa procedura.
