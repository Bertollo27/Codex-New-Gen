# Specifica: Profili dei giocatori e amici

**Cartella**: `specs/005-profili-amici`
**Creata**: 15/12/2026
**Stato**: approvata da Nico (15/12/2026 03:30: «porta in back end anche la creazione di un profilo, gli amici… pagina del profilo personale; per il momento la sostanza, back snello e solido pronto a sostenere il front»)
**Origine**: seguito di `specs/004-telefoni-al-tavolo`. Vision (non ora): campagne pubbliche, richieste di partecipazione, rete fra PC diversi.

## Scenari d'uso
### Storia 1 · Creare un profilo (P1)
Un giocatore crea il suo profilo anche senza invito (nome unico su questo PC, parola, email facoltativa); entrerà nelle campagne con un invito o col master.
### Storia 2 · La pagina del profilo personale (P1)
In una risposta sola: il profilo (nome, email, presentazione), i dispositivi, le partite coi suoi PG, amici e richieste, le ultime attività. Il giocatore cambia nome, email, presentazione e parola (dando quella vecchia).
### Storia 3 · Amici (P1)
Vengono proposti tutti i giocatori con cui si condivide almeno una partita; si cerca per nome (almeno 2 lettere); si chiede, si accetta, si rifiuta o si toglie. Due richieste incrociate fanno subito amici.
### Storia 4 · Registro delle attività (P2)
Ogni profilo ha il suo registro: profilo creato, ingressi e dispositivi, conferme, campagne, tavolo, amicizie, cambi. Mai parole, gettoni o codici.

## Requisiti
- **RF-01** `giocatore.registra`: profilo senza invito, dispositivo ricordato.
- **RF-02** `giocatore.profilo` e `giocatore.modifica`; nomi unici senza distinguere maiuscole.
- **RF-03** Indice profilo → campagne nella rubrica, tenuto da lega/slega, così proposti e pagina non aprono tutte le campagne.
- **RF-04** `giocatore.amici`, `giocatore.amici.proposti|cerca|chiedi|accetta|togli`; gli altri profili si vedono solo con nome e presentazione.
- **RF-05** Registro in `dati/accoglienza/registro.jsonl`, una riga per attività.

## Dove stanno i dati (risposta a Nico)
Profili, dispositivi, amicizie, indice delle partite: `dati/accoglienza/rubrica.json` sul PC del master (solo impronte di parole e gettoni). Attività: `dati/accoglienza/registro.jsonl`. Legami profilo → PG: nel file della campagna. Tunnel e posta: registro del centralino. La memoria del giocatore (la sua copia) sta sul suo dispositivo.
