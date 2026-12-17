# Lavori del distretto Storia

Chi sta facendo cosa, le regole del campo e le decisioni di Nico (CA6-CA8). Prima di iniziare ogni thread legge `flusso.md`, questo file e il progetto del suo cantiere (`cantieri/<cantiere>/progetto/`), e li aggiorna nella stessa PR che cambia il lavoro.

- Ramo del distretto: `distretto/storia` (riprende `main`; a `main` solo al collegamento, dopo il sì di Nico). I rami dei cantieri (`cantiere/storia-<cantiere>`) nascono da qui.
- Cantieri: `trama` (F1, F2, F3, F4), `quest` (F5, F6, F7, F8), `scena` (F9, F10, F11, F12), `scontri` (F13, F14).

## Chi lavora

Coordinatore del distretto (dal 17/12/2026): thread «Coordinare il distretto Storia di NG». Tiene allineati cantieri, manifesti e cruscotto, raccoglie le decisioni in attesa e riferisce a Nico.

| Thread | Cantiere | Passi | Adesso (17/12) |
|---|---|---|---|
| Progettare l'editor della trama di NG | trama | F1-F4 | demo v5 (14/12), aspetta il parere di Nico |
| Progettare l'editor delle quest di NG | quest | F5-F8 | demo v6 sulle tre lenti (14/12), aspetta il parere di Nico |
| Progettare l'editor delle scene di NG | scena | F9-F12 | demo con la mappa del dialogo (14/12), aspetta il parere di Nico |
| Progettare l'editor degli scontri di NG | scontri | F13, F14 | demo Chi · Dove · Prova (14/12), aspetta il parere di Nico |

## Regole del campo

Una scena è un passo di quest visto da un'altra parte (SC5); uscite, prove e scontri muovono i passi della quest (PC14); i testi si citano per codice (SC1). Le entità usano i prefissi del core (`pg`, `quest`, `luogo`, `ogg`): il distretto non ne fa di propri. Parole interne col prefisso `storia`. Le forme dei dati provvisorie dei lavori in prova stanno in `moduli/storia/forme/` (CA11): al core vanno solo a pagina approvata e processo nel back, mai PR al core per lavori in prova.

## Decisioni di Nico

- 16/12/2026: tre livelli core > distretto > cantiere (CA7-CA9); nasce il distretto Storia con i cantieri Trama, Quest, Scena e dialogo, Scontri.
- 17/12/2026: il distretto ha un coordinatore (thread «Coordinare il distretto Storia di NG»), come Mondo 3D, Suono e Mappe.

## Decisioni in attesa

- Parere di Nico sulle quattro demo (trama 1E6XpeciJ86e4AyDLJ4Q2r, quest QbJQKAdwjf34Z7K1N3goRc, scena MjEyq8wCKi4HpeoHZTbTfN, scontri CMfVWasZnoZeVVXFF1MnnG), ferme dal 14/12.
- Il prefisso `storia` va nell'elenco unico del core (`condiviso/prefissi.json`) prima della prima parola interna.
