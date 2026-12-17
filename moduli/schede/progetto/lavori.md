# Lavori del distretto Schede

Chi sta facendo cosa, le regole del campo e le decisioni di Nico (CA6-CA8). Prima di iniziare ogni thread legge `flusso.md`, questo file e il progetto del suo cantiere (`cantieri/<cantiere>/progetto/`), e li aggiorna nella stessa PR che cambia il lavoro.

- Ramo del distretto: `distretto/schede` (riprende `main`; a `main` solo al collegamento, dopo il sì di Nico). I rami dei cantieri (`cantiere/schede-<cantiere>`) nascono da qui.
- Cantieri: `schede-tipo` (F1, F2, F3, F4), `giocatori` (F5, F6, F7).

## Chi lavora

Coordinatore del distretto (dal 17/12/2026): thread «Coordinare il distretto Schede di NG». Tiene allineati cantieri, manifesti e cruscotto, raccoglie le decisioni in attesa e riferisce a Nico.

| Thread | Cantiere | Passi | Adesso (17/12) |
|---|---|---|---|
| Progettare l'editor delle schede di NG | schede-tipo | F1-F4 | blocchi approvati (14/12); demo v7 (chi ha scritto, manca / da controllare, approvazione provvisoria) |
| Progettare il tool di approvazione unico | (core, lo usa schede-tipo) | — | demo v1 del mattone, aspetta il parere di Nico; le schede lo montano solo dopo il suo sì |
| Progettare l'editor dei PG di NG | giocatori | F5-F7 | fasi e demo approvate (14/12), da portare nel programma |

## Regole del campo

Tutto è costruito sul campo di scheda comune (PC1-PC9); il PG è una scheda del tipo PG. Le entità usano i prefissi del core. Parole interne col prefisso `schede`.

## Decisioni di Nico

- 14/12/2026: schede in 4 blocchi (Nasce e chi è · Racconto e aspetto · Vita · Al tavolo) sotto il Modello del tipo; PG in 4 blocchi (Regole · Chi è · Legami · Crescita).
- 16/12/2026: tre livelli core > distretto > cantiere (CA7-CA9); nasce il distretto Schede con i cantieri Schede per tipo e petali, Giocatori.
- 17/12/2026: le schede sono l'ambiente che fa girare i motori: chiare e semplici, utente e automatico si distinguono al volo, mancanti e da controllare attirano l'attenzione; si approva con un tool unico, anche campo per campo (thread a parte). Il distretto ha un coordinatore (thread «Coordinare il distretto Schede di NG»).

## Decisioni in attesa

- Il prefisso `schede` va nell'elenco unico del core prima della prima parola interna.
- Tool di approvazione unico: parere di Nico sulla demo JNWqqQwhwn1k2wSjyTv3je; sta nel core (Revisione), quindi passa dalla procedura del core.
- Ricetta dei petali (F3-F4): c'è solo nel blocco «Al tavolo» della demo delle schede, senza demo propria.
- Tavolo › Giocatori: da proporre.
- Forme provvisorie del distretto (campo di scheda, PG) in `moduli/schede/forme/` (CA11): al core solo a pagina approvata.
