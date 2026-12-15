# Specifica: Telefoni al tavolo senza riabbinamenti

**Cartella**: `specs/004-telefoni-al-tavolo`
**Creata**: 15/12/2026
**Stato**: bozza, in attesa dei chiarimenti di Nico (M26)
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

## Requisiti (bozza)
- **RF-01** Profilo del giocatore con codice fisso, indipendente dalle campagne.
- **RF-02** Dispositivi ricordati: un gettone per dispositivo, revocabile, che non contiene chiavi dei servizi (A34).
- **RF-03** Partecipazione = legame profilo → PG → campagna, stato di gioco della campagna; nasce da un invito.
- **RF-04** Tavolo aperto: il server del master annuncia «aperto» e ogni dispositivo legato lo trova da solo.
- **RF-05** Ogni dispositivo ha la sua porta e le sue code (C11); collegamenti dal centralino (A34).

## Da chiarire
- [DA CHIARIRE 1] Come si accede la prima volta: email con codice, oppure account Google/Apple.
- [DA CHIARIRE 2] Dove vivono i profili: in un servizio online comune già adesso, o per ora sul PC del master.
- [DA CHIARIRE 3] Giocatori a distanza da subito, o per ora solo nella stessa rete di casa.
- [DA CHIARIRE 4] Più PG dello stesso profilo nella stessa campagna; più dispositivi dello stesso profilo insieme.
- [DA CHIARIRE 6] Strada fra telefoni e PC del master. Proposta: il server del master è il «server temporaneo» che si apre col tavolo; una rubrica online minima (profili, legami, indirizzo del tavolo aperto) fa trovare il tavolo; in casa collegamento diretto da subito; da fuori collegamento diretto WebRTC, con un ponte che inoltra solo quando il diretto non riesce. Il collo di bottiglia del Codex di prima erano i calcoli di presentazione sul PC, non la strada (A19-A28: il PC manda solo differenze, ogni dispositivo disegna da sé).
- [DA CHIARIRE 5] Cosa resta sul telefono a tavolo chiuso e cosa si sincronizza quando si riapre.
