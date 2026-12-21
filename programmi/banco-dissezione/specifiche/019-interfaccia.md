# Specifica 019: interfaccia un passo alla volta (prima consegna: impianto e Scheletro)

**Da**: Nico, 21/12/2026 05:20 («sistemare interfacce e layout; la libreria chiudibile; il flusso non è chiaro, troppe cose
assieme»), 06:37 (disegno a lato come filo conduttore, solo i punti della schermata, scegli e piazza, niente tutto schermo
per le mani), 06:41 (Forma resta; superfici dopo la divisione; riepilogo spezzato), 06:40 (via libera: «quando arrivano?»),
06:41-06:46 (il «centra» dei punti: c'è, va reso visibile). Demo: https://claude.ai/artifact/SCmu3EhX4ummWHc8oozzRg

## Cosa entra

1. **Quattro passi in alto**: 1 Scheletro, 2 Zone e pezzi, 3 Forma, 4 Riepilogo (le fasi di prima: Punti, Colore, Strati;
   il Riepilogo per ora è solo un segnaposto). Si riparte dall'ultimo passo aperto.
2. **Libreria a scomparsa**: aperta all'avvio per scegliere il modello, si chiude da sola quando il modello si apre,
   «☰ Libreria» la riapre. «Importa analisi» e «Restituisci il file» stanno nella libreria, sotto «Altro».
3. **Disegno di riferimento** a lato in ogni passo. Nello Scheletro ha cinque schermate (Tronco, Braccia, Gambe, Mano sx,
   Mano dx) col conto dei punti sistemati; si accendono solo i punti della schermata: ambra da guardare, verde sistemato
   (ritoccato o segnato a mano), grigio manca. Aprire una schermata inquadra i suoi punti e sceglie il primo da guardare.
4. **Scegli e piazza**: punto scelto sul disegno, clic sul modello = il punto va al centro del volume lungo il raggio (sulla
   superficie per naso, sommità e punte); poi si sceglie da solo il prossimo da guardare. Ctrl+Z lo riporta indietro.
5. **Mani senza tutto schermo**: la schermata della mano stima i punti dalla bambola la prima volta e mostra la mano
   ingrandita nel disegno; il modello si avvicina alla mano nella sua vista.
6. **Centra**: «⊙ Al centro del volume» in evidenza, coi centimetri di distanza, e la pallina bianca sul modello dove porta
   il punto (come nel cantiere); tasto C. Doppio clic sul modello: la camera si centra lì e si avvicina; il secondo clic
   del doppio clic non piazza una seconda volta.
7. **Meno cose assieme**: «Parti da qui», «Segna a mano» ed elenco dei punti chiusi sotto voci a scomparsa; la catena
   automatica chiusa in fondo.

## Fatto quando

- Prova nella finestra (`prove/disegno-finestra.cjs`) sull'orco: libreria chiusa dopo l'apertura e riaperta dal pulsante;
  Braccia accende 6 punti e sceglie il primo; clic sul modello piazza in meno di 0,1 s e passa al prossimo; il doppio
  clic piazza una volta sola; la mano sx dal disegno ha 21 punti; nessun errore. Le prove nella finestra di prima
  (mani, segna, colore, chiusura) restano verdi coi nuovi percorsi.

## Aggiunta 0.4.2: i punti che le foto non trovano

- Nico 21/12 14:51: «dal disegno guida… poter selezionare un punto non ancora piazzato per aggiungerlo». Un punto grigio
  («manca») sul disegno ora si sceglie: l'avviso dice di cliccare sul modello, e il clic lo aggiunge lì (centro del
  volume, o superficie per naso, sommità e punte), segnato a mano; Ctrl+Z lo toglie. Si salva con lo scheletro.
- Prova: `prove/disegno-finestra.cjs` (collo del piede mancante, aggiunto e salvato).

## Aggiunta 0.4.3: anteprima e centro del volume al clic

- Nico 21/12 15:45: «hai tolto la previsualizzazione del centro volumetrico e il centra automatico quando piazzo i
  punti?». Ora col mouse fermo sul modello (80 ms) la pallina bianca mostra dove andrebbe il punto scelto; il clic lo
  mette lì: centro lungo il raggio, poi al centro del volume nella fetta (o dello spessore per palmo e nocche), come
  «⊙ Al centro». Se il clic sfiora il bordo si cerca poco più in là. Fuori dal modello torna la proposta di prima.
- Un punto messo col clic è «segnato a mano» e si salva anche a più di 50 cm da dove l'avevano messo le foto (il limite
  resta per i ritocchi coi cursori e la maniglia).
- Prova: `prove/disegno-finestra.cjs` (dopo il clic «⊙ Al centro» dice 0,5 cm; niente più BC-0001).

## Fuori (prossime consegne)

- Zone e pezzi dalla scansione automatica (voce «pezzi_proposta», formato pezzi-proposta/1 del thread dello studio dei
  pezzi), revisione col pennello, conferma della divisione, gruppi e tag.
- Superfici col foglio aspirato, verifica e approvazione; Riepilogo spezzato con le schede.
