# Motore del tempo

> Quando leggerla: quando si tocca l'orologio, il calendario o lo scorrere del tempo.

Motore del tempo (Nico 15/12/2026, `specs/007-motore-tempo/`): primo motore vero sul nucleo (`server/tempo/`). Tempo in minuti dall'anno 1, calendario e fasce nelle regole del motore (un gioco li cambia col suo profilo). Orologio del mondo + orologi dei PG in differita (`gioco_orologi`, migrazione 005), che si ricongiungono da soli quando arrivano all'ora del mondo. Porta unica `tempo.scorri` con `tempo.anteprima` prima (chiedere conferma lo decidono le regole: Chiedi sempre, Solo i salti lunghi, Automatico), Mano del master `tempo.imposta`, `tempo.riallinea`; Riporta = `motore.annulla`. Dà stagione e ora alla scheda delle variabili (per PG), la scadenza «giorno», e chiama i ganci `alPassareDelTempo` con le fasce attraversate. È l'ora del mondo: il tempo della scena sta sui dispositivi (A35-A37). Prove: `test/tempo.test.ts`.
