# Specifica: Codici fissi, indici e database della campagna

**Cartella**: `specs/002-codici-indici-database`
**Creata**: 15/12/2026
**Stato**: approvata da Nico (15/12/2026, «Perfetto procedi pure»), punti 1 e 2 dell'elenco del lavoro solo back
**Origine**: regole V1 (codice fisso), V6 (indici pronti, mai scansioni), V9 (entità con codice fisso e posto nella matrioska dei luoghi), B6 (i legami puntano al codice, mai al percorso); CLAUDE.md: migrazioni numerate e consecutive, contenuto del mondo separato dallo stato di gioco.

## Scenari d'uso

### Storia 1 · Ogni entità ha un codice che non cambia mai (P1)
Il master (o un editor, o l'IA) crea un'entità del mondo: un PG, un PNG, una quest, un luogo, un oggetto. Il programma le dà un codice fisso fatto di tipo e àncora (es. `png-5H2D`). Il master la rinomina e la sposta dentro un altro luogo quante volte vuole: il codice resta lo stesso, e tutto ciò che la nomina continua a trovarla.

**Prova indipendente**: creare un PNG dentro un luogo, rinominarlo, spostarlo in un altro luogo, rileggerlo dal codice.

**Scenari di accettazione**:
1. **Dato** un tipo ammesso, **quando** si crea un'entità, **allora** riceve un codice `tipo-XXXX` unico nella campagna.
2. **Dato** un'entità, **quando** si rinomina o si sposta, **allora** il codice non cambia.
3. **Dato** un luogo, **quando** si prova a metterlo dentro sé stesso o dentro un suo figlio, **allora** il programma rifiuta.
4. **Dato** un'entità che contiene altre entità, **quando** si prova a toglierla, **allora** il programma rifiuta e dice quante ne contiene.

### Storia 2 · I motori trovano le entità subito, senza cercare (P1)
Un motore chiede «chi è `png-5H2D`», «cosa c'è dentro `luogo-K2M8`», «tutti i PNG»: la risposta arriva da un indice già pronto in memoria, non da una scansione.

**Prova indipendente**: con 20.000 entità, 10.000 letture per codice, per contenitore e per tipo finiscono in pochi millisecondi.

**Scenari di accettazione**:
1. **Dato** l'indice caricato, **quando** si legge per codice, contenitore o tipo, **allora** non si interroga il database.
2. **Dato** una scrittura, **quando** avviene, **allora** l'indice si aggiorna solo per quella voce.
3. **Dato** il programma riavviato, **quando** si apre la campagna, **allora** l'indice si ricostruisce in una sola lettura.

### Storia 3 · Ogni campagna ha il suo database, che cresce per migrazioni (P1)
Ogni campagna è un file a sé. Quando il programma cambia la forma dei dati, la campagna si aggiorna da sola con migrazioni numerate, una dopo l'altra, e il contenuto del mondo resta separato dallo stato di gioco.

**Scenari di accettazione**:
1. **Dato** una campagna nuova, **quando** si apre, **allora** il file nasce con tutte le migrazioni applicate.
2. **Dato** una campagna vecchia, **quando** si apre con un programma più nuovo, **allora** si applicano solo le migrazioni mancanti, in ordine.
3. **Dato** l'elenco delle migrazioni, **quando** si controlla, **allora** i numeri sono consecutivi da 001 e ogni tabella è del mondo (`mondo_`) o dello stato di gioco (`gioco_`).
4. **Dato** una migrazione che fallisce, **quando** si applica, **allora** la campagna resta com'era prima.

### Casi limite
- Tipo sconosciuto, nome vuoto, contenitore inesistente: rifiutati con un messaggio chiaro.
- Identificativo di campagna con caratteri strani (percorsi, punti): rifiutato.
- Una campagna aperta da un programma più vecchio delle sue migrazioni: rifiutata, per non rovinarla.

## Requisiti
- **RF-01** Tipi di entità ammessi: `pg`, `png`, `quest`, `luogo`, `ogg` (le famiglie già usate dalle pagine). Codice = tipo + `-` + àncora di 4 segni.
- **RF-02** Un'entità ha codice, tipo, nome, contenitore (`dentro`, il codice di un'altra entità o nessuno), date. Le altre informazioni arriveranno con le schede, una migrazione alla volta.
- **RF-03** Indice in memoria per campagna: per codice, per contenitore, per tipo; aggiornato a ogni scrittura, ricostruito in una lettura all'apertura.
- **RF-04** Un file di database per campagna nella cartella dei dati (`dati/campagne/<id>.codex`).
- **RF-05** Migrazioni numerate e consecutive in un'unica cartella; ognuna si applica tutta o niente; la versione è scritta nel file.
- **RF-06** Le tabelle si chiamano `mondo_*` (contenuto) o `gioco_*` (stato di gioco); nessun «oggi» unico per campagna nello stato di gioco (l'orologio sarà per PG, regola dei gruppi in differita).
- **RF-07** Azioni: crea, leggi, elenco (per tipo o contenitore), cambia (nome, contenitore), togli.

## Criteri di riuscita
- **CR-01** 10.000 letture dall'indice su 20.000 entità in meno di 50 ms.
- **CR-02** Rinominare o spostare non cambia mai il codice (prova automatica).
- **CR-03** Le prove controllano numerazione e prefissi delle migrazioni.

## Ipotesi
- Il database usa SQLite di Node (`node:sqlite`), senza dipendenze nuove.
- Le pagine (Ingresso, bolle, Bacheca) restano sulle loro simulazioni finché Nico non approva il loro passaggio: queste azioni sono la base che useranno.
