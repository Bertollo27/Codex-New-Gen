# Piano: Cassaforte e centralino del nucleo

**Cartella**: `specs/001-cassaforte-centralino` | **Data**: 15/12/2026 | **Specifica**: [spec.md](spec.md)

## In breve
Due moduli del nucleo nel back, senza pagina: la **cassaforte** (valori sensibili cifrati AES-256-GCM, chiave fuori dai dati) e il **centralino** (registro delle connessioni, servizi noti, spine per tipo di asset con ricerca comune, filtro licenze, crediti, registro delle operazioni). Il front li userà solo per nome d'azione.

## Contesto tecnico
- **Linguaggio**: TypeScript eseguito da Node ≥ 22.18 senza compilazione (come il resto del server).
- **Dipendenze**: nessuna nuova; solo `node:crypto`, `node:fs`, `fetch` di Node.
- **Salvataggio**: file JSON nella cartella dei dati (`CODEX_DATI`): `cassaforte/cassaforte.json`, `centralino/connessioni.json`, `centralino/registro.jsonl`. Niente database ancora: questi dati sono del programma, non del mondo.
- **Chiave della cassaforte**: 32 byte casuali in un file fuori dai dati (`CODEX_CHIAVE_CASSAFORTE`, di base `~/.codex-new-gen/chiave-cassaforte`), creato alla prima chiave. Copiare la cartella dei dati (backup, altro PC) non porta chiavi leggibili.
- **Prove**: `node --test` con servizi finti (fetch iniettato), cartelle temporanee; nessuna chiamata di rete nelle prove.
- **Vincoli**: ricerca in parallelo con tempo massimo 8 s per servizio; le chiavi mai nelle risposte, nel registro, negli errori.

## Controllo della costituzione
- I. Italiano e metri: sì (testi, commenti, nomi).
- II. Prima la pagina: eccezione dichiarata. Nico ha approvato di partire dal back per questi moduli del nucleo (15/12/2026); non c'è una pagina da simulare, il pannello Connessioni verrà dopo e userà queste azioni.
- III. Back unico giudice: tutto nel server; nessuna pagina tocca chiavi. La prova esistente sulle pagine resta valida.
- IV. Niente righe superflue: niente prelievo in libreria, niente database, niente pagina. Solo i servizi che servono adesso alle tre spine e a Forge.
- V. Motori vergini: cassaforte e centralino non conoscono nessun gioco.
- VI. Pezzi ripresi: dal Codex di prima solo la lezione (chiavi nei «Network secrets», mai nel repo; Freesound già usato per la libreria audio); nessun codice copiato. Annotato in `docs/pezzi.md`.
- Dati e chiamate: codici fissi `ch-`/`cn-` (V1), percorsi diretti, nessuna scansione.

## Struttura
```
server/nucleo/codici.ts          àncore dei codici fissi (V1)
server/nucleo/cassaforte.ts      cifratura, custodia, uso solo interno
server/centralino/licenze.ts     licenze ammesse e crediti (B12)
server/centralino/servizi.ts     servizi noti: freesound, openverse, polyhaven, forge
server/centralino/centralino.ts  registro connessioni, ricerca comune, prove, registro operazioni
server/azioni/centralino.ts      azioni del catalogo (cassaforte.*, centralino.*)
condiviso/tipi.ts                forme dei dati scambiati (Spina, Connessione, RisultatoRicerca…)
test/cassaforte.test.ts, test/centralino.test.ts
```
`server/avvio.ts`: le azioni diventano asincrone (`await esegui`).

## Azioni
| Azione | Fa |
|---|---|
| `cassaforte.elenco` | chiavi custodite: codice, nome, connessione, data, leggibile; mai il valore |
| `centralino.servizi` | servizi noti con spine, tipo, se chiedono chiave |
| `centralino.connessioni` | registro delle connessioni |
| `centralino.collega` | nuova connessione (servizio, chiave o indirizzo, spine) |
| `centralino.cambia` | accende/spegne, cambia chiave, indirizzo, spine |
| `centralino.scollega` | toglie la connessione e la sua chiave |
| `centralino.prova` | prova una connessione e ne annota l'esito |
| `centralino.cerca` | ricerca comune su una spina: parole, tag |
| `centralino.registro` | ultime operazioni |
