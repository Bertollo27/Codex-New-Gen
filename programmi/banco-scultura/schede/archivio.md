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
