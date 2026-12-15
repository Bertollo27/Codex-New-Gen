# Specifica: Scheda delle variabili con ereditarietà

**Cartella**: `specs/006-scheda-variabili`
**Creata**: 15/12/2026
**Stato**: bozza, in attesa dei chiarimenti di Nico (M26)
**Origine**: regole V3-V4 del Doc Regole NG (scheda delle variabili = vocabolario unico, base = Situazione del Codex di prima; ereditarietà dall'alto, mondo › … › stanza); punto 4 dell'elenco del lavoro solo back. Sostanza da `codex/condiviso/situazione.ts` del Codex di prima (assi, parole a matrioska, intensità).

## Obiettivo
Un vocabolario unico di ASSI e PAROLE per tutta la campagna (le stesse parole servono ai motori, alle librerie e ai tag), e per ogni entità la sua SITUAZIONE: per ogni asse la parola che vale, scritta lì o ereditata dal contenitore, con l'origine sempre visibile. Letture immediate da un indice in memoria.

## Scenari d'uso
### Storia 1 · Il vocabolario (P1)
La campagna parte da una tabella di base (gli assi del Codex di prima: stagione, ora, meteo, ordine, condizione, folla, evento, controllo) e la cambia: assi e parole nuovi, parole figlie con la madre (temporale → pioggia), parola di base per asse.
### Storia 2 · La situazione ereditata (P1)
Il master scrive «inverno» sulla regione: tutte le città e stanze dentro sono in inverno finché una non dice altro. Ogni valore dice da dove viene (scritto qui, ereditato da X, base dell'asse).
### Storia 3 · Forzature veloci al tavolo (P2)
Il master forza «temporale» su una zona per la scena: vale fino alla scadenza, poi torna l'ereditato. Stato di gioco, non contenuto.
### Storia 4 · Intensità (P2)
Accanto alla parola, un numero 0-100 (leggera/media/forte) che dice quanto.

## Requisiti (bozza)
- **RF-01** Tabella degli assi della campagna (contenuto), con base pronta; parole a matrioska; asse e parola validati in scrittura.
- **RF-02** Situazione scritta per entità (contenuto, `mondo_*`) e forzature veloci (stato di gioco, `gioco_*`, scadenze del nucleo).
- **RF-03** Lettura risolta: forzatura → scritto sull'entità → contenitore più vicino → … → base dell'asse; ogni asse con l'origine.
- **RF-04** Indice in memoria per campagna, rifatto solo quando cambia qualcosa; risposta senza query per lettura.
- **RF-05** Registro con Annulla del nucleo per i cambi di tabella e di situazione.

## Da chiarire
1. Tabella di base = gli 8 assi del Codex di prima, cambiabile dalla campagna?
2. Chi eredita: solo i luoghi, o anche PNG, oggetti e quest dal luogo in cui stanno?
3. L'intensità 0-100 resta?
4. Forzature al tavolo con le scadenze del nucleo (mano, e poi scena, sessione, giorno)?
5. Stagione e ora: le scrive il motore del tempo per ogni gruppo (non si scrivono a mano)?
