# Specifica 014: lo spezzato e «✓ Approva il manichino»

**Da**: Nico, 19/12/2026 16:17 (ogni pezzo della bambola sul suo osso), 19:29-19:36 (lo spezzato è la stessa posa a catena
della bambola di paragone, con le lunghezze tarate osso per osso: niente buchi), 23:05 (regola delle coppie), 20/12 05:06
(catena a cancelli: spezzato con lo scheletro ufficiale; strati, gusci, pelle e isometriche dopo «✓ Approva il
manichino»); 21/12 00:56 («procedi con tutto, regole di miglioramento»).

## Cosa entra

1. **Calcolo** (funzioni pure, `src/bambola/spezzato.ts`): la posa a catena della bambola sullo scheletro; ogni pezzo si
   allunga lungo il suo osso fino al punto del modello e di traverso prende la scala media del corpo (spalle, anche,
   busto), per la sua grossezza tarata se c'è; snodi a sfera uguali in tutte le direzioni. Il perno cade sul punto
   d'ancora del modello (anche, spalle, gomito, ginocchio, caviglia), se no a catena dal padre.
2. **Regola delle coppie**: dei due lati si tiene l'allungamento più vicino alla mediana di tutti i pezzi, e vale per
   entrambi.
3. **Lo calcola il programma** (azione `banco.spezzato`): legge scheletro ritoccato e bambola dal fascicolo, salva la voce
   «spezzato» (per gruppo perno, rotazione, matrice di scala; le misure lungo e traverso). Serve lo scheletro ufficiale
   (cancello); senza anche o spalle BD-0023. La grossezza, quando arriva (pezzo seguente), entra come ingresso controllato
   (fattore 0,5-1,6, spostamento entro 10 cm).
4. **Da solo**: con lo scheletro ufficiale e la bambola letta la pagina chiede lo spezzato appena serve (manca o da rifare).
5. **Nella vista** (fase Punti): la bambola dentro il modello, vista attraverso; 👁 Spezzato la spegne e la riaccende (si
   ricorda).
6. **✓ Approva il manichino**: approvazione «manichino» sulla firma dello spezzato; apre strati, gusci, pelle e
   isometriche. Un ritocco dello scheletro richiude tutto da solo (firma cambiata).
7. **Miglioramenti rispetto al cantiere**: lo spezzato non vive nella pagina ma nel fascicolo, firmato; l'approvazione non
   è nella memoria del browser ma un cancello della catena.

## Fatto quando

- Prove pure: sullo scheletro della bambola lo spezzato è la bambola; su un modello doppio i pezzi raddoppiano coi perni sui
  punti; grossezza; regola delle coppie; errore senza anche.
- Prove del Banco: cancello dello scheletro ufficiale, grossezza sbagliata rifiutata, voce fatta, strati al cancello fino
  all'approvazione del manichino.
- Prova nella finestra (`prove/spezzato-finestra.cjs`) sull'orco: dopo «✓ Scheletro ufficiale» la bambola si monta da sola
  (130 ms), si vede dentro il modello, «✓ Approva il manichino» apre gli strati, 👁 spegne.

## Fuori (per ora)

- La taratura della grossezza (fette del modello e della bambola, pezzo per pezzo, affinamento, simmetria): pezzo seguente.
- Le dita nello spezzato.
