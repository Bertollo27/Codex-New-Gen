# Specifica: Nucleo comune dei motori

**Cartella**: `specs/003-nucleo-motori`
**Creata**: 15/12/2026
**Stato**: approvata da Nico (15/12/2026, «ok inizia a scriverli»), punto 3 dell'elenco del lavoro solo back
**Origine**: istruzioni di progetto (MOTORI: processi automatici e contestualizzati, regolabili dalle impostazioni della campagna e modificabili a mano al tavolo e sulla singola scheda; ritocchi veloci e permanenti; impostazioni a blocchi «matrioska» con profili predefiniti e personalizzati; costruite una volta nel nucleo e ereditate da ogni motore); decisioni di Nico 11/12/2026 (un ritocco a mano non blocca la programmazione: gli automatismi ripartono dal valore ritoccato); costituzione V.

## Scenari d'uso

### Storia 1 · Il master regola un motore a blocchi con i profili (P1)
Ogni motore ha le sue regole in blocchi annidati. A ogni blocco il master sceglie un profilo (per esempio spento, leggero, realistico) che cambia tutto il contenuto sotto; poi rifinisce voce per voce e, se vuole, salva il risultato come profilo con un nome. Vede sempre da dove viene ogni valore.

**Scenari di accettazione**:
1. **Dato** un motore, **quando** il master sceglie un profilo per tutto il motore e un altro per un blocco, **allora** il blocco usa il suo e il resto quello generale, e ogni valore dice da quale profilo viene.
2. **Dato** un ritocco su una voce, **quando** il master sceglie di nuovo il profilo di un blocco più grande, **allora** scelte e ritocchi sotto quel blocco si azzerano.
3. **Dato** un valore del tipo sbagliato o una regola che il motore non ha, **quando** si prova a scriverlo, **allora** il programma rifiuta.
4. **Dato** un blocco rifinito, **quando** il master lo salva con un nome, **allora** nasce un profilo della campagna con codice fisso, già scelto; i profili predefiniti del motore non si possono togliere.

### Storia 2 · Ritocchi a mano dei due tipi (P1)
Sulla singola scheda il master cambia per sempre la programmazione di quell'entità; al tavolo fa un ritocco veloce per qualcosa di straordinario, che scade da solo (fine della scena, della sessione, del giorno, o quando lo toglie lui) e poi si torna alla programmazione.

**Scenari di accettazione**:
1. **Dato** un ritocco permanente su una scheda, **quando** la campagna cambia profilo, **allora** quella scheda resta sulla sua programmazione e le altre seguono la campagna.
2. **Dato** un ritocco veloce legato alla scena, **quando** la scena cambia, **allora** il valore torna da solo quello di prima, senza scritture.
3. **Dato** un ritocco veloce «a mano», **quando** il master preme «Torna al programma», **allora** sparisce.
4. **Dato** una scadenza che adesso non esiste (nessuna scena aperta), **quando** si chiede, **allora** il programma lo dice.
5. **Dato** un'entità tolta, **quando** succede, **allora** i suoi ritocchi permanenti se ne vanno con lei.

### Storia 3 · Registro con Annulla (P1)
Ogni cambio alle regole dei motori finisce in un registro e si può annullare; l'Annulla non passa sopra cambi più recenti sulle stesse regole.

### Storia 4 · I motori leggono subito (P2)
Un motore chiede il valore di una regola migliaia di volte: la risposta arriva da una memoria, rifatta solo quando quel motore cambia.

## Requisiti
- **RF-01** Un motore si iscrive con id, nome, famiglia, albero delle regole di base e profili predefiniti; profili incoerenti con l'albero si rifiutano all'iscrizione.
- **RF-02** Catena del valore: base → profili scelti (dal blocco più grande al più piccolo) → ritocchi della campagna → ritocco permanente della scheda → ritocchi veloci del tavolo (il più recente vince); ogni valore porta la sua origine.
- **RF-03** Scadenze dei ritocchi veloci iscritte dai motori che le conoscono (scena, sessione, giorno); «mano» sempre disponibile; il nucleo non conosce scene o sessioni.
- **RF-04** Ritocchi permanenti = contenuto del mondo; ritocchi veloci = stato di gioco.
- **RF-05** Registro unico con Annulla per tutti i cambi del nucleo; un'azione che tocca più righe si annulla tutta insieme.
- **RF-06** Le letture dei motori non toccano il database finché le regole di quel motore non cambiano.

## Criteri di riuscita
- **CR-01** 10.000 letture di una regola in meno di 50 ms.
- **CR-02** Un ritocco veloce scaduto smette di valere senza nessuna scrittura.
- **CR-03** Ogni cambio del nucleo è nel registro e si annulla.

## Ipotesi
- Nessun motore vero è ancora iscritto: il primo sarà il motore del tempo. Le prove usano un motore neutro di prova.
- Le basi delle regole arriveranno dai pacchetti dei giochi quando ci saranno; per ora le porta il motore.
- Il pannello dei motori nelle Impostazioni e la Mano del master al Tavolo useranno queste azioni; le pagine si fanno dopo.
