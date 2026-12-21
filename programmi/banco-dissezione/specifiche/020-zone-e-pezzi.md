# Specifica 020: zone e pezzi (seconda consegna dell'interfaccia)

**Da**: Nico, 21/12/2026 06:37 («in zone dal disegno posso selezionare la zona e aggiungerne aggiuntive; il disegno delle
zone si aggiorna; sul modello zone ingrandibili; dopo il riconoscitore rifinitura a mano con strumenti soliti e conferma
della divisione; divisi tutti i pezzi si classificano in gruppi e tag»), 06:41 («già qui si può catalogare con i tag»),
06:45 («automatizzerei… i pezzi ancora da classificare, poi una schermata di review con un pennello… scansionato a pezzi
l'intero modello»). Formato della scansione concordato col thread dello studio dei pezzi.

## Cosa entra

1. **Scansione a pezzi** (pezzi-proposta/1, voce «pezzi_proposta»): per ogni triangolo, nell'ordine comune, tipo, sicurezza
   e zona del corpo. Entra col modello se accanto c'è `<chiave>.pezzi_proposta.json`, o con «Importa analisi…»; si
   controlla tutta prima di salvarla (`src/colore/proposta.ts`). La stessa scansione non si importa due volte.
2. **Pezzi da rivedere**: la scansione diventa un pezzo per ogni tipo dentro ogni zona del corpo («stivale · gambe»), con
   materiale «da taggare» (la pelle «pelle»), senza i triangoli mai visti; una volta sola per scansione.
3. **Disegno**: le sette zone del corpo (testa, busto, braccia, mani, gambe) sono riquadri cliccabili: grigio senza pezzi,
   azzurro da rivedere, verde confermata. «+ Zona in più» aggiunge una zona (mantello, arma…).
4. **Revisione di una zona**: sceglierla inquadra i suoi pezzi; sul modello si vedono solo loro, ognuno col suo colore,
   anche sopra la texture. Il ritocco usa gli attrezzi di sempre (pennello, colore, fino ai margini…): la scelta azzurra
   va nel pezzo giusto con «⤵» e lascia gli altri pezzi; «✓ Registra» fa un pezzo nuovo della zona. «✓ Conferma la
   divisione» segna la zona in verde; un ritocco dopo la riapre.
5. **Gruppi e tag** su ogni pezzo: gruppo (Corpo, Vestito, Armatura, Accessorio) e tag liberi. Si salvano con le zone
   (zone-colore/1, campi facoltativi `corpo`, `gruppo`, `tag`, `confermate`, `corpi_extra`).
6. **Meno cose assieme**: vista, confronto, lente, margini e pattern chiusi sotto voci a scomparsa.

## Fatto quando

- Prove pure (`test/proposta.test.ts`): pezzi per zona del corpo e materiali giusti, mai visti fuori, incerti contati;
  proposte sbagliate fermate col motivo; ingresso accanto al modello e con «Importa analisi» una volta sola; zone con
  corpo, gruppo e tag accettate, valori sbagliati rifiutati.
- Prova nella finestra (`prove/zone-finestra.cjs`) sull'orco con una scansione finta: 7 zone da rivedere sul disegno; il
  busto mostra i suoi 2 pezzi; pennello + «⤵» sposta i triangoli; gruppo, tag e conferma restano dopo la riapertura.

## Fuori (prossime consegne)

- La scansione che parte da sola sul pc2 (lavoro nuovo del riconoscitore, da concordare).
- Superfici col foglio aspirato, verifica e approvazione; Riepilogo spezzato con le schede.
