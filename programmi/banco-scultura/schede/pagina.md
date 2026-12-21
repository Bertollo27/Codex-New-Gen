# Scheda: finestra del Banco di scultura

| Voce | Valore |
|---|---|
| Cosa fa | Masse e versioni a sinistra; modello, strumenti e barra al centro; pannello dello strumento, scheda della massa e chat a destra |
| File | `src/pagina/{pagina,lavoro,motore,vista,strumenti,gesti,masse,chat,misure,chiamate,stato}.ts`, `index.html`, `stile.css`; `src/programma/{principale,ponte}.ts` |
| Porte | `window.scultura.azione(nome, dati)`, `scegliRicetta()`, `esempio()` |
| Strumenti | Scegli massa; pennelli Gonfia, Sgonfia, Argilla, Stendi, Amalgama, Strato, Appiattisci, Taglio, Spigolo, Solco, Liscia, Tira, Proboscide, Maschera; Estrusore e Stira a maniglia; Riferimento, Sezione, Righello; Puntina e Freccia per la chat |
| Impostazioni | per strumento, in `localStorage` alla chiave `scultura.impostazioni` |
| Tasti | Ctrl+Z annulla l'ultimo ritocco, `[` e `]` cambiano il raggio, F inquadra il modello |
| Prove | a mano nel browser (Playwright con un ponte finto) il 21/12: busto, scelta massa, gonfia, tira, salva, chat con proposta, versione prima, sezione |
| Limiti noti | la finestra Electron vera va provata sul pc2; l'immagine di riferimento non si salva fra un'apertura e l'altra |
