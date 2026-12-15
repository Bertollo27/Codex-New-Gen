# Specifica: Telefoni al tavolo senza riabbinamenti

**Cartella**: `specs/004-telefoni-al-tavolo`
**Creata**: 15/12/2026
**Stato**: bozza con le decisioni di Nico, un chiarimento aperto (M26)
**Origine**: richiesta di Nico 15/12/2026 01:44. Nel Codex di prima il master associava a mano l'email del giocatore e i telefoni si riabbinavano a ogni sessione. Regole C11 (ogni dispositivo ha la sua porta), A34 (chiavi e collegamenti solo dal centralino).

## Obiettivo di adesso
Un dispositivo che entra con un PG di un profilo legato a una campagna entra al tavolo di quella campagna come quel PG, a nome del proprietario del profilo, senza nessun altro abbinamento.

## Vision (da tenere nel disegno dei dati, da NON costruire ora)
Campagne private (inviti agli amici) o pubblicate (regole, posti, descrizione, accesso libero o con conferma), richieste di partecipazione, amicizie, registro degli utenti.

## Scenari d'uso

### Storia 1 · Il primo ingresso, una volta sola (P1)
Il giocatore accede al suo profilo sul dispositivo una sola volta; il dispositivo resta ricordato finché lui o il master non lo tolgono.

### Storia 2 · Il legame profilo → PG → campagna (P1)
Il giocatore entra in una campagna con un invito del master (codice o link) e sceglie o crea il suo PG. Da lì il legame è permanente: non si rifà mai più.

### Storia 3 · Il tavolo aperto si trova da solo (P1)
Quando il master apre il tavolo, i dispositivi dei profili legati lo vedono e ci entrano con un tocco, ognuno dalla sua porta. A tavolo chiuso il dispositivo resta nel suo ambiente con la sua memoria (scheda, diario).

**Scenari di accettazione**:
1. **Dato** un profilo legato a un PG di una campagna e un dispositivo già ricordato, **quando** il master apre il tavolo, **allora** il dispositivo entra come quel PG senza codici né email.
2. **Dato** un dispositivo tolto dal giocatore o dal master, **quando** prova a entrare, **allora** viene rifiutato.
3. **Dato** un dispositivo che cade e torna, **quando** si ricollega, **allora** riprende dal punto in cui era, senza fermare gli altri (C11).
4. **Dato** un profilo senza PG nella campagna, **quando** prova a entrare al tavolo, **allora** il server rifiuta: il giudice è il server.

## Decisioni di Nico (15/12/2026 01:58)
- **Beta: server sul PC del master**, con una **rubrica dei dispositivi**; si accende con «Avvia sessione» e si spegne con «Termina sessione». Il server è solo la funzione che accoglie i giocatori (da telefono o da PC).
- **Il programma del master è un programma vero** (installer, .exe), non una pagina del browser. (Lavoro a parte: installer e finestra del programma.)
- **Niente servizio, ponte o server online per ora**: arriverà se mai nascerà una vera rete di connessioni. Il disegno dei dati resta pronto per spostare la rubrica online.

## Requisiti
- **RF-01** Profilo del giocatore con codice fisso, slegato dalle campagne; nasce sul dispositivo del giocatore e si registra nella rubrica del master al primo ingresso.
- **RF-02** Rubrica dei dispositivi nel server del master: un gettone per dispositivo, revocabile dal master o dal giocatore; i gettoni non contengono chiavi dei servizi (A34) e nella rubrica stanno solo come impronta.
- **RF-03** Primo ingresso una volta sola con un invito del master (QR o codice breve, a scadenza); dopo, il dispositivo resta ricordato.
- **RF-04** Partecipazione = legame profilo → PG → campagna, stato di gioco della campagna; permanente.
- **RF-05** «Avvia sessione» apre la porta di accoglienza, «Termina sessione» la chiude; i dispositivi ricordati ritrovano da soli il PC del master (indirizzo ricordato + ricerca nella rete di casa) ed entrano col loro PG.
- **RF-06** Ogni dispositivo ha la sua porta e le sue code (C11); il server decide solo gli esiti e manda differenze, i dispositivi disegnano da sé (A19-A28).
- **RF-07** Un profilo può avere più PG nella stessa campagna (si sceglie all'ingresso) e più dispositivi insieme.
- **RF-08** A sessione chiusa il dispositivo tiene la sua copia (scheda, diario) e si riallinea alla riapertura; il giudice resta il server del master.

## Da chiarire
- [DA CHIARIRE] Nella beta servono giocatori fuori casa? Senza servizio online serve un indirizzo fisso del PC del master (un tunnel installato solo sul suo PC, nulla sui telefoni); altrimenti solo rete di casa.
