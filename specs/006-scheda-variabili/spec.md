# Specifica: Scheda delle variabili con ereditarietà

**Cartella**: `specs/006-scheda-variabili`
**Creata**: 15/12/2026
**Stato**: approvata da Nico (15/12/2026 03:40, «procedi con 1 e 2 in sequenza»); i 5 chiarimenti presi come proposti (tutti sì), da rivedere se Nico dice altro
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

## Chiarimenti (proposte prese, 15/12/2026)
1. Vocabolario di partenza = gli 8 assi del Codex di prima, cambiabile e allargabile dalla campagna.
2. Eredita tutta la matrioska delle entità: luoghi, e PNG, oggetti e quest dal luogo in cui stanno.
3. Intensità 0-100 accanto alla parola (null = media).
4. Forzature con le scadenze del nucleo; vincono su tutto ciò che sta sotto, poi torna l'ereditato.
5. Stagione e ora («fonte: tempo») non si scrivono a mano: le darà il motore del tempo per gruppo.

## Fuori da questa specifica
- La regola di scelta delle versioni delle voci di libreria (famiglia, aspetto, quando, disordine): arriva col pool delle librerie.
