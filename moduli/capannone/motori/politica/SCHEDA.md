# Motore politico e delle fazioni

> Quando leggerla: prima di toccare fazioni, ranghi, governi, cariche, casate, genealogie o influenza sulle aree, o
> prima di scrivere un motore che li usa (voci e fama per le taglie, mercato per i dazi, crescita per il rango).

Filone E del piano del capannone. Proposta e risposte di Nico: Doc «Motore politico e delle fazioni di NG: regole da
decidere» https://claude.ai/artifact/6dPzb38mVsEgytuQVGNqng . Il motore non ha tabelle sue: nascita delle fazioni,
ingressi, cambi di rango e uscite sono fatti sul giornale (generi `fazione`, `legame` con tipo `fazione-<rango>`,
`fazione-uscita`), così l'Annulla vale per tutto.

## Regole decise da cui nasce

- Aree per scopo (Nico 14/12): geografica, economica, politica, culturale, pericolo, influenza. Il motore politico
  tiene **politica** e **influenza** (tappa 4).
- **Forma di governo fissa** (Nico 14/12, precisata il 17/12): la danno l'ambiente di lore se impostato, poi la
  campagna, altrimenti è libera; cambia solo con nodi di quest. Chi governa e chi tiene le cariche può cambiare
  (successioni, mosse) dentro la stessa forma (tappa 2).
- **Casate** (Nico 17/12): prima da storia e lore se impostata, poi il seme genera ciò che manca. Alberi di 3
  generazioni per le maggiori, 1 per le minori, avi generati al bisogno (domanda 4). Casate vive in stile Crusader Kings
  (domanda 6) (tappa 3).
- **La fazione è una persona collettiva** (domanda 1, Nico 17/12): la sua stima la calcola il motore delle relazioni
  con le stesse regole, e un fatto toccato a un membro pesa per rango: capo pieno, dignitario metà, membro un quarto.
- **Card solo per i cambiamenti grossi, importanti e da verificare** (domanda 2): il resto parte da solo. Un PNG
  legato a quest o eventi è immortale: invece di morire scompare per un mese; un controllo segnala il PNG chiave che
  «muore» più volte e lo porta all'attenzione del master (tappa 2).
- **Mosse una a settimana** (domanda 3), a impatto moderato per cominciare, ma da un grosso catalogo (intrighi,
  assassinii…) legato alle **attitudini** della casata, il suo modo tipico di comportarsi (tappa 5).
- **Successione** (domanda 5): se la morte del reggente non viene dalla storia, card di conferma col successore e i
  collegamenti di trama da sistemare o aggiornare (tappa 2).
- **Giocatori** (domanda 7): vedono solo ciò che conoscono o ciò che è noto. La conoscenza comune il Codex la propone al
  master quando i PG arrivano in un luogo nuovo, con l'assegnazione a mano di chi sa cosa (regola di tutti i motori).
- **Rango sociale** (domanda 8): i titoli nobiliari stanno sopra i ranghi dei mestieri (tappa 3).
- **Beni ed eserciti** (idea di Nico, 17/12): le casate sviluppano beni produttivi e commerciali; con abbastanza oro un
  corpo armato col mantenimento che cresce in modo esponenziale, così nessuna casata schiaccia gli equilibri (tappa 6).
- Il programma non conosce nessun gioco: tipi di fazione, titoli e forme di governo sono parole del pacchetto.

## Tappa 1: fazioni e membri

- Una fazione ha un codice fisso `FZ-…` (lo dà chi la crea: storia, lore o seme), nome, tipo, sede e segretezza:
  **pubblica** (tutti sanno che c'è), **discreta** (la sa chi la incontra), **segreta** (solo i membri). Si conosce
  anche imparando il fatto della sua nascita (`faConoscere`, per la conoscenza comune proposta al master).
- Ranghi: capo, dignitario, membro, affiliato. **Il capo è uno solo**: chi lo era diventa dignitario nella stessa
  transazione. Un cambio di rango scrive il legame nuovo e poi chiude il vecchio; annullarlo riporta il rango di prima.
- Un'uscita (o una cacciata) è un fatto che resta nella storia e chiude il legame; annullata l'uscita, la persona torna
  dentro col rango di prima.
- **Cosa sa la fazione**: ciò che ha vissuto lei (chi, testimone, o l'ha subito se non è segreto) e ciò che c'era un
  suo membro di adesso a fare, vedere o subire. Non si scrive una conoscenza per fatto: le relazioni leggono i fatti
  dell'altra persona e il motore tiene quelli che la fazione sa. Ciò che un membro impara dopo (voci, indagini) non
  passa ancora alla fazione: arriva con voci e fama.
- La fazione stima persone e altre fazioni sulla stessa scala (−100..+100, 9 gradini). Il master la ritocca come per le
  persone (veloce o permanente).
- Ai giocatori (`perGiocatori`): le fazioni che conoscono, la parola del gradino verso di loro, il loro rango. Mai i
  punti né i motivi.
- Matrioska: motore `politica` con i profili **Spento** (fazioni e ranghi restano, nessuna stima) e **Fermo** (di base).
  **Vivo** arriva con le mosse (tappa 5). Numeri da tarare: peso dell'affiliato 0,1, memoria delle fazioni 90 giorni.

## Cosa offre

`new Politica(giornale, { regole?, regoleRelazioni? })`, poi `fonda` / `fattoFazione`, `entra` (anche cambio di rango),
`esce`, `faConoscere`, `ritocca`, `fazione`, `fazioni`, `membri`, `capo`, `rango`, `fazioniDi`, `conosce`, `sa`,
`stimaVerso`, `almeno`, `perGiocatori`, `chiudi`. Forme in `forme/politica.ts`.

## Misure (banco a 500 PNG, 16 fazioni, 25 fatti ogni 15 minuti, 4 stime di fazione per scatto)

| Dove | Scatto p95 | Giorno peggiore | Mese | Note |
|---|---|---|---|---|
| container, 17/12, prima versione | 26,9 ms | 2185 ms | 34,4 s | una conoscenza scritta per fatto e fazione |
| container, 17/12, cosa sa calcolato | 10,3 ms | 947 ms (rosso) | 15,8 s | nessuna conoscenza scritta |
| container, 17/12, solo le righe che contano | 5,3 ms | 470 ms | 9,7 s | stessa impronta: stesse stime |

Ottimizzazioni (1° giro): la fazione non scrive una conoscenza per fatto, la calcola; della persona stimata si leggono
solo i fatti in cui ha agito (e, per i pochi generi «al contrario» come i ritocchi, quelli che ha subito), non quelli in
cui era testimone. Il costo che resta cresce piano con la storia della persona stimata: se sul pc2 il giorno è rosso,
il passo dopo è un indice in memoria fazione → persona → fatti, tenuto ascoltando il giornale.
