# Passaporto del core

Deciso da Nico il 17/12/2026 (thread «Blindare il filtro sul core di NG»): tutto ciò che entra nel core passa dal
filtro anti vibe coding di VibeRight (strato Rifinito, 13 controlli). Il controllo non si salta.

## Dove gira

- **In automatico** (`test/passaporto.test.ts`, insieme alle prove che già c'erano): righe per file (max 400),
  doppioni, codice morto, errori ingoiati, stato nascosto nel server, azioni senza prova, cartelle senza scheda,
  `eval`, versioni fissate e perché di ogni libreria (`docs/dipendenze.md`), TypeScript rigoroso. Con le prove di
  prima: pagine senza logica, segreti, licenze, codici d'errore, tempi, avvio da copia pulita (le Prove su GitHub).
- **Nel riquadro «Passaporto»** della PR al core: la Guardia del core blocca la PR se manca o se una voce non dice
  «verde» (con la prova) o «eccezione» (col sì di Nico in chat). Lì si dichiarano anche i controlli che una macchina
  non misura: il pezzo fa solo ciò che dice la sua scheda, casi limite e d'errore provati sul vero, convalida dei dati
  in ingresso, forme dei dati scritte in `condiviso/`.

## Il debito di prima

Il core approvato prima del 17/12 non era passato dal passaporto. Quello che non va è in
`test/passaporto-debito.json`: **può solo scendere**. Una voce nuova fa fallire le prove; una voce sistemata si
toglie dal file alla prima PR al core (le prove la segnalano). Mai alzare il debito né spegnere un controllo per
avere il verde: si chiede un'eccezione a Nico. Il giro di rifinitura del debito si fa pezzo per pezzo, col mestiere
`rifinisci`.

## Modello del riquadro, nella descrizione della PR

```
## Passaporto

- **Pagina**: verde, test/pagine-senza-logica.test.ts
- **Doppioni**: verde, test/passaporto.test.ts
- **Forme**: verde, forme nuove in condiviso/tipi.ts (…)
- **Sicurezza**: verde, segreti + ingressi controllati in … 
- **Prove**: verde, caso limite e d'errore in test/…
- **Tempi**: verde, …
- **Dipendenze**: verde, nessuna nuova / docs/dipendenze.md
- **Errori**: verde, codici NG-… in condiviso/errori.ts
- **Solo la scheda**: verde, fa solo ciò che dice docs/schede/…
- **Scheda**: verde, docs/schede/…
- **Lunghezza**: verde, test/passaporto.test.ts
- **Stato**: verde, …
- **Avvio**: verde, Prove su GitHub da copia pulita
```

Le voci seguono la tabella dei difetti classici di VibeRight (manifesto `08-strati.md`), nello stesso ordine.
