# Specifica: Telecomando di navigazione

**Da**: Nico, 15-16/12/2026 (thread «Provare la navigazione a telecomando in NG»). **Demo approvata**:
https://claude.ai/artifact/Y6Eh1anoWoGk2CvtZkTggm (versione 1797450308-dfd3). **Stato**: pagina con simulazioni.

## Cosa approva Nico (16/12 22:46)
- Il telecomando **sostituisce** la navigazione a sigillo fra le pagine. Del sigillo resta solo il ⚙ delle impostazioni.
- Approvato tutto **fino all'orologio e alla barra di stato**:
  - colonna a sinistra che **non si chiude mai del tutto**: da ridotta mostra il percorso acceso, si apre solo col clic;
  - da ridotta, il percorso su **almeno 3 cilindri rotanti** (ambiente, pagina, sotto-pagina): al centro il corrente
    per esteso, ai lati le pagine vicine; la rotella gira il cilindro, la pagina cambia solo col clic sul centro;
  - da aperta, il selettore **a fasce**: clic = sceglie la casella e mostra le sue voci nella fascia sotto;
    doppio clic = apre la sua schermata; il **percorso acceso** resta evidenziato; riclic su un passaggio acceso =
    si torna alla fascia di quel passaggio; aprendo le fasce sotto l'**orologio non si sposta**, si stringono le fasce;
  - **Tab** = schermata gemella (Mappa → Glifo → Bacheca); **Maiusc+Tab** = stessa pagina fra Officina e Tavolo;
  - **orologio**: da ridotto digitale grande (ore 0-23, minuti 0-59), rotella su ore ±1 h, su minuti ± lo scatto;
    da aperto analogico con lancette trascinabili; l'ora cambiata è una **proposta** (oro) che si conferma col ✓
    (pop-up del motore del tempo) o si azzera con ✕; ▲▼ = fase vicina;
  - **barra di stato** sotto l'ora: meteo, musica, calendario (linguette della pulsantiera) e TV, che apre il
    **pannello libero** in sovraimpressione.
- **Pannello libero** (stile di tutti i pannelli in sovraimpressione di NG): si sposta e si ricorda posizione e modo;
  modi 📌 fisso, ▭ si riduce alla barra quando il cursore esce, ⇤ si nasconde nel bordo lasciando una striscia che lo
  riapre; ✕ lo chiude del tutto.
- **Giocatori** (approvato): solo **al Tavolo** e solo con **giocatori connessi**. Da ridotto una riga per giocatore:
  token (porta al PG), barra dei PF, scheda, inventario, cosa vede sul suo dispositivo, stato della connessione. Da
  aperto restano token, PF e stato. Il token **brilla**: rosso = bloccato in attesa del master (clic = pop-up della
  richiesta e fuoco sull'entità), giallo = mano alzata; **il rosso vince sempre**. Scheda e inventario mettono il PG in
  fuoco: la Bacheca prepara la scheda e la bolla si apre sulla mappa.

## Fuori da qui (da progettare piano piano, Nico 16/12)
La **pulsantiera** (meteo, musica, calendario, il resto): le linguette ci portano, ma le schermate restano «da
progettare». Le proposte della barra a bordo tratteggiato (tempo di sessione, richieste, scontro) non entrano.
Lo schermo del giocatore («cosa vede») e il contenuto della TV sono «da collegare».
