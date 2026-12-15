# Specifica: Motore del tempo

**Cartella**: `specs/007-motore-tempo`
**Creata**: 15/12/2026
**Stato**: approvata da Nico (15/12/2026 03:40, «procedi con 1 e 2 in sequenza»)
**Origine**: decisioni di Nico del 10/12/2026 (orologio unico in minuti, scatti di 15 minuti, pop-up di conferma con la durata modificabile, fasi alba/mattina/pomeriggio/tramonto/notte, durata libera, «Arriva il…», tornare indietro), del 15/12/2026 (orologio per PG dei gruppi in differita, niente data unica; due orologi: l'ora del mondo è questo motore, il tempo della scena è un metronomo sui dispositivi, A35-A37), richiesta del thread delle recite (uscita «cambio di fascia»). Sostanza da `server/mondo/tempo.ts` del Codex di prima (PR 482).

## Scenari d'uso
### Storia 1 · Far passare il tempo con l'anteprima (P1)
Una sola porta: per minuti, fino alla prossima fascia, o fino a una data (con la fascia). Prima l'anteprima (da, a, durata in parole, giorni, stagioni attraversate, fasce attraversate, testi dei ganci, se va chiesta conferma), poi la conferma.
### Storia 2 · Quando chiedere conferma (P1)
Regole del motore nel nucleo: oltre quanti minuti chiedere, e per genere (riposo, viaggio, lavoro, scontro). Profili: Chiedi sempre, Solo i salti lunghi, Automatico.
### Storia 3 · Gruppi in differita (P1)
L'orologio del mondo e, solo per i PG in differita, un orologio loro. Un gruppo di PG fa passare il suo tempo; quando arriva all'ora del mondo torna a seguirlo da solo; il master può riallinearlo.
### Storia 4 · La Mano del master e Riporta (P1)
Il master mette l'ora che vuole, anche indietro; ogni passo è nel registro del nucleo e «Riporta indietro» è il suo Annulla.
### Storia 5 · Il tempo dà agli altri (P1)
Stagione e ora alla scheda delle variabili (per PG); la scadenza «giorno» ai ritocchi veloci e alle forzature; i ganci a chi vuole sapere che il tempo passa, con le fasce attraversate (recite dei PNG).

## Requisiti
- **RF-01** Tempo in minuti dall'inizio dell'anno 1; calendario (mesi, giorni, stagioni per mese, fasce con l'ora d'inizio) nelle regole del motore: un gioco lo cambia col suo profilo. Base neutra: 12 mesi da 30 giorni.
- **RF-02** `tempo.anteprima` non scrive; `tempo.scorri` scrive e chiama i ganci; durata solo in avanti.
- **RF-03** `gioco_orologi` (migrazione 005): «mondo» + PG in differita; nessuna data unica.
- **RF-04** `tempo.imposta` (anche indietro), `tempo.riallinea`; registro e Annulla del nucleo.
- **RF-05** `registraFonteTempo` della scheda delle variabili, scadenza «giorno», `alPassareDelTempo(nome, fn)`.

## Fuori da questa specifica
- L'orologio a lancette (front, al coordinatore). Viaggi, lavori, fine scontro che propongono la durata: arrivano coi loro motori. Rimanda di un evento: arriva con gli eventi. Meteo e luna: col pannello del meteo.
