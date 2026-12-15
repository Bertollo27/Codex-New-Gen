# Specifica: Importa asset (mattone comune degli editor)

**Da**: Nico, 15/12/2026 (thread «Costruire cassaforte e centralino nel back di NG»). **Stato**: pagina in prova sulle simulazioni.

## Perché
Per risparmiare tempo si costruisce il pacchetto **Medieval Fantasy** riusando gli asset già fatti (le versioni **a colori**),
ma senza buttarli dentro alla rinfusa: ogni asset passa dalla filiera ed entra già nel formato di NG, con i tag.
Lo scopo di questa prima fase è **il processo di automazione**: lo si costruisce importando insieme una scheda alla volta,
e ogni passo fatto insieme diventa un bottone. Da quello che resta fuori nasce il censimento per impostare il pacchetto base.

## Cosa fa
- È un **mattone comune**: ogni editor di asset lo apre al suo interno. Filiera, censimento, nomi e codici sono uguali per
  tutti; l'analisi tecnica (passo 2) la dà ogni libreria. Si parte dalla libreria delle superfici.
- Si lavora **una scheda di variante alla volta** (la prima: «Assi di legno», 22 texture vecchie a coppie e terne).
- **Filiera**: 1 Fonte (dati vecchi → assi della scheda col dizionario dei sinonimi) · 2 Analisi tecnica (superfici: misura,
  buchi trasparenti, scala in metri, luce, doppioni; giunture nella prova ripetuta 3×3) · 3 Tag solo dalla lista chiusa, con la
  sicurezza (sotto 70 = dubbio) · 4 Nome NG dai valori degli assi, cartella della scheda, codice fisso · 5 Revisione di Nico:
  correggi (luce, contrasto, saturazione; l'originale resta), entra o fuori col motivo.
- I passi si fanno in ordine; rifarne uno chiede di rifare quelli dopo; le decisioni di Nico restano.
- La **scheda di variante** mostra gli assi (si cambiano: valori e assi nuovi) e la **copertura** su due assi, con i buchi.
- **Chiudi la scheda**: chi entra resta col suo codice; chi è fuori va nel censimento col motivo.

## Fuori da qui
I suoni (si fanno da zero; quelli legati a un effetto entrano con l'effetto). Le regole del pacchetto stanno nella categoria
«Eccezioni di sviluppo» del Doc delle regole.
