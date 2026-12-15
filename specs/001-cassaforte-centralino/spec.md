# Specifica: Cassaforte e centralino del nucleo

**Cartella**: `specs/001-cassaforte-centralino`
**Creata**: 15/12/2026
**Stato**: approvata da Nico (15/12/2026, «si può partire dalla scrittura del codice per questi moduli core»)
**Origine**: regola A34 proposta nel Doc Regole NG (chiavi, accessi e sicurezza solo nel cuore: il centralino) e regola B12 proposta (licenze ammesse e crediti automatici). Solo back: il pannello «Connessioni» delle Impostazioni verrà dopo, semplice e senza demo.

> A34: «Chiavi, accessi e sicurezza stanno solo nel cuore principale: è il centralino. Un ambiente protetto custodisce le informazioni sensibili. Un registro tiene connessioni, chiavi e permessi dei vari account. I collegamenti passano tutti dal centralino: servizi online e programmi locali (Forge e gli altri moduli). Ci sono spine per tipo di asset (per esempio suoni, modelli 3D, immagini), non una per servizio, con una ricerca comune a parole chiave e tag. Ogni editor usa la spina del suo tipo. Nessun editor tiene chiavi proprie, e le chiavi non escono mai verso front, telefoni o file del repository.»
>
> B12: licenze ammesse CC0, pubblico dominio e CC BY 2.5/3.0/4.0, con i crediti generati in automatico.

## Scenari d'uso

### Storia 1 · Il master collega un servizio e la chiave resta al sicuro (P1)
Il master sceglie un servizio (per esempio Freesound per i suoni), incolla la sua chiave una volta sola e il programma la custodisce nella cassaforte. Da quel momento nessuna pagina, nessun telefono e nessun file del repository vede più la chiave: si vede solo che c'è, a quale connessione serve e quando è cambiata.

**Perché P1**: senza un posto sicuro per le chiavi nessun servizio online si può collegare.

**Prova indipendente**: collegare un servizio con una chiave, poi leggere tutte le risposte del programma e il contenuto della cartella dei dati: la chiave non compare in chiaro da nessuna parte.

**Scenari di accettazione**:
1. **Dato** un servizio che chiede una chiave, **quando** il master lo collega con la chiave, **allora** la connessione compare nel registro con il suo codice fisso e la chiave risulta «impostata», senza il suo valore.
2. **Dato** un file della cassaforte copiato su un altro PC o in un backup, **quando** qualcuno lo apre, **allora** non può leggere le chiavi (la chiave che le apre sta fuori dalla cartella dei dati).
3. **Dato** un servizio che chiede una chiave, **quando** il master prova a collegarlo senza chiave, **allora** il programma rifiuta e dice cosa manca.

### Storia 2 · Gli editor cercano asset da una spina per tipo (P1)
Un editor (suoni, immagini, modelli 3D) chiede al centralino «cerca suoni: martello, fucina». Il centralino interroga tutte le connessioni accese di quella spina insieme, scarta ciò che ha una licenza non ammessa e risponde con un elenco unico, già con i crediti scritti.

**Perché P1**: è il motivo per cui il centralino esiste: una ricerca comune, non una per servizio.

**Prova indipendente**: con due servizi finti collegati alla stessa spina, una ricerca restituisce i risultati di entrambi, senza le licenze escluse, con il credito pronto.

**Scenari di accettazione**:
1. **Dato** che due connessioni servono la spina «suoni», **quando** si cerca per parole chiave, **allora** arrivano i risultati di tutte e due in un solo elenco, con la fonte di ognuno.
2. **Dato** un risultato con licenza non commerciale o sconosciuta, **quando** arriva dal servizio, **allora** il centralino lo scarta.
3. **Dato** un risultato CC BY, **quando** arriva, **allora** porta il credito già scritto (titolo, autore, licenza, fonte).
4. **Dato** che un servizio non risponde o va in errore, **quando** si cerca, **allora** gli altri rispondono lo stesso e l'errore di quel servizio è segnalato, senza mai mostrare la chiave.
5. **Dato** che si indicano dei tag, **quando** si cerca, **allora** restano solo i risultati che hanno tutti quei tag.

### Storia 3 · Il master vede e governa tutte le connessioni (P2)
Il master vede l'elenco delle connessioni (servizi online e programmi locali come Forge) con stato, spine servite, ultimo uso ed esito; può spegnerle e riaccenderle, cambiare la chiave o l'indirizzo, provarle e scollegarle. Ogni passaggio finisce nel registro del centralino.

**Perché P2**: serve al governo quotidiano, ma la ricerca funziona già con le connessioni appena create.

**Prova indipendente**: spegnere una connessione e verificare che la ricerca non la usi più; scollegarla e verificare che la sua chiave sparisca dalla cassaforte; leggere il registro.

**Scenari di accettazione**:
1. **Dato** una connessione spenta, **quando** si cerca nella sua spina, **allora** non viene interrogata.
2. **Dato** un programma locale (Forge), **quando** il master lo prova, **allora** il centralino dice se risponde all'indirizzo registrato.
3. **Dato** una connessione scollegata, **quando** si guarda la cassaforte, **allora** la sua chiave non c'è più.
4. **Dato** qualunque operazione (collega, cambia, prova, cerca, scollega), **quando** avviene, **allora** il registro la annota con data, connessione ed esito, mai con la chiave.

### Casi limite
- Chiave vuota o fatta di soli spazi: rifiutata.
- Servizio sconosciuto o spina sconosciuta: rifiutati con un messaggio chiaro.
- Un servizio che risponde dopo troppo tempo: dopo un tempo massimo la ricerca va avanti senza di lui.
- Un messaggio d'errore di un servizio che contiene la chiave: la chiave viene coperta prima di uscire.
- La chiave della cassaforte manca (prima accensione): si crea da sola; se manca ma la cassaforte ha già chiavi (PC nuovo, cartella copiata), le chiavi vecchie risultano «da reinserire» invece di far fallire il programma.

## Requisiti

### Requisiti funzionali
- **RF-01** La cassaforte custodisce i valori sensibili cifrati su disco; la chiave che li apre sta fuori dalla cartella dei dati del programma.
- **RF-02** Nessuna azione del catalogo restituisce il valore di una chiave; si vede solo nome, codice, connessione che la usa, data dell'ultimo cambio e se è leggibile.
- **RF-03** I valori delle chiavi si usano solo dentro il server, quando il centralino chiama un servizio.
- **RF-04** Il registro delle connessioni tiene per ognuna: codice fisso (tipo + àncora, es. `cn-5H2D`), servizio, nome, spine servite (i permessi), chiave collegata, indirizzo (per i programmi locali), acceso/spento, ultimo uso ed esito.
- **RF-05** I servizi noti sono un elenco del server, ognuno con le spine che può servire, se è online o locale e se chiede una chiave.
- **RF-06** Spine per tipo di asset: suoni, immagini, modelli 3D. Una ricerca comune per spina, a parole chiave e tag, interroga in parallelo tutte le connessioni accese che servono quella spina.
- **RF-07** Licenze ammesse: CC0, pubblico dominio, CC BY 3.0 e CC BY 4.0; tutto il resto si scarta nel server.
- **RF-08** Ogni risultato porta il credito già scritto in italiano (titolo, autore, licenza, fonte); per CC0 e pubblico dominio il credito è facoltativo ma c'è comunque.
- **RF-09** Il registro del centralino annota ogni operazione (data, operazione, connessione, esito) e non contiene mai valori di chiavi.
- **RF-10** I programmi locali (Forge) sono connessioni come le altre, con un indirizzo e una prova di raggiungibilità.
- **RF-11** Gli errori dei servizi escono con la chiave coperta.
- **RF-13** Scarti permanenti (Nico 15/12/2026): un asset scartato per sempre (servizio + codice esterno) non torna nelle ricerche finché il master non lo riprende; lo scarto per una sola ricerca resta della pagina.
- **RF-12** I dati della cassaforte e del registro stanno nella cartella dei dati, fuori dal repository.

### Entità
- **Chiave (in cassaforte)**: codice fisso `ch-XXXX`, nome, valore cifrato, date.
- **Connessione**: codice fisso `cn-XXXX`, servizio, spine, chiave collegata, indirizzo, stato, ultimo uso.
- **Servizio**: id, nome, tipo (online/locale), spine possibili, se chiede la chiave.
- **Risultato di ricerca**: id esterno, titolo, autore, licenza, fonte, anteprima, tag, credito, connessione da cui arriva.
- **Voce del registro**: quando, operazione, connessione, esito.

## Criteri di riuscita
- **CR-01** Nessuna risposta del programma, nessun file del repository e nessun file in chiaro nei dati contiene il valore di una chiave (prova automatica).
- **CR-02** Una ricerca su una spina risponde con i risultati di tutte le connessioni accese; un servizio lento non la blocca oltre 8 secondi.
- **CR-03** Il 100% dei risultati restituiti ha una licenza ammessa e un credito.
- **CR-04** Ogni operazione sul centralino lascia una voce nel registro.

## Ipotesi
- Le chiavi sono del programma installato sul PC, non di una campagna: stanno nei dati del programma, separati dal contenuto del mondo e dallo stato di gioco.
- Primi servizi: Freesound (suoni, chiave), Openverse (immagini e suoni, senza chiave), Poly Haven (modelli 3D, CC0, senza chiave), Forge (programma locale). Altri si aggiungono come voci dell'elenco dei servizi.
- Il prelievo di un asset in libreria (scaricare, codice fisso, cartelle) arriva con le librerie degli asset, argomento ancora da affrontare: questa specifica si ferma alla ricerca con crediti.
- Il pannello «Connessioni» delle Impostazioni userà queste azioni; la pagina si fa dopo.
