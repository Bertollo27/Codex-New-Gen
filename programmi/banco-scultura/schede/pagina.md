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

## Cronologia delle azioni (0.8.8, Nico 21/12; dalla 0.8.10 la classe sta nella base comune)

Sotto gli attrezzi: le ultime azioni (10, impostazione `scultura.cronologia` in localStorage, da 3 a 30). Clic su una
voce = annulla o ripete fino a subito dopo quell'azione. «✕» su un gesto fatto sui modelli = lo toglie da solo, le
azioni dopo restano: a ogni vertice si sottrae lo spostamento di quel gesto (dopo − prima). Se le azioni dopo hanno
toccato gli stessi vertici la ✕ diventa gialla e serve un secondo clic (risultato approssimato). Linguette per
strumento («Tutte» + una per attrezzo usato) per arrivare all'azione; sui pulsanti degli attrezzi un numerino con quante
azioni ci sono, oro sull'ultima. Le modifiche della scultura in argilla si annullano solo tornando indietro.
