# Scheda: archivio, regole dello scultore e azioni

| Voce | Valore |
|---|---|
| Cosa fa | Tiene le sculture, le versioni e la chat; le regole dello scultore rispondono ai messaggi di Nico |
| File | `src/laboratorio/{archivio,regole,controlli,azioni,errori}.ts`, `src/forme/ricetta.ts` |
| Dati | `<dati>/sculture/SCU-nnnn/{scultura.json, versioni/vN.json, chat.json}`, `<dati>/registro.jsonl` |
| Azioni | `scultura.elenco`, `scultura.nuova`, `scultura.apri`, `scultura.salvaVersione`, `scultura.annullaVersione`, `scultura.scrivi`, `scultura.esito`, `scultura.nota` |
| Errori | BS-0001 … BS-0009; BC-0001 (dato non valido), BC-0009 (azione sconosciuta) della base comune |
| Prove | `test/archivio.test.ts` (7) + le prove della base comune |
| Limiti noti | la chat si riscrive intera a ogni messaggio (va bene fino a qualche migliaio di messaggi) |

## Bozza: il lavoro non salvato non si perde (0.5.0)

Come nel Banco di dissezione: ogni modifica non ancora salvata come versione va sul disco entro un secondo e mezzo in
`sculture/SCU-…/bozza.json` (versione di partenza, ricetta, ritocchi e lo storico delle ultime 20 situazioni). Alla
riapertura della scultura il lavoro riprende da lì; Ctrl+Z / «Annulla» torna indietro un passo alla volta anche dopo un
riavvio. «Salva versione» la trasforma in versione (resta `bozza.salvata.json`); lasciare le modifiche la mette da parte
(`bozza.scartata.json`). In alto l'avviso fisso «⚠ Non salvato» dice l'ora dell'ultima copia sul disco.
