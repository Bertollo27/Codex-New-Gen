# Specifica 012: «✋ Segna a mano»

**Da**: Nico, 20/12/2026 13:47 (foto assistita: «📷 Parti da qui» e «✋ Segna a mano», 7 clic più 9 facoltativi, bambola
portata sui clic), 21/12 01:14 (i punti si mettono nella vista di sempre: la foto a parte era «atroce»); 21/12 00:56
(«procedi con tutto, regole di miglioramento»).

## Cosa entra

1. **Nella vista** (fase «1 · Punti»): «✋ Segna a mano» apre una barretta in alto che dice quale punto cliccare. Un clic
   fermo mette il punto, trascinare gira il modello. ↶ Indietro (Backspace, Ctrl+Z), Salta questo, ✓ Fatto, ✕ (Esc) per
   uscire senza cambiare niente. Mentre si segna, lo scheletro e i suoi tasti tacciono.
2. **Ordine**: sommità della testa, anche, polsi, caviglie; poi spalle, gomiti, ginocchia, punte dei piedi, naso. Testa e
   anche non si saltano e servono per «✓ Fatto». Il lato è quello del modello (se ti guarda, il sinistro è alla tua destra).
3. **Il punto** è al centro del volume lungo il raggio del clic (a metà fra la prima superficie e quella dopo); se il clic
   sfiora il bordo si cerca poco più in là; fuori dal modello non si mette.
4. **I punti mancanti** li stima la bambola del modello (specifica 011) a riposo, portata sui clic: giro attorno all'alto,
   scala, spostamento (minimi quadrati). Gomito e ginocchio, se mancano, a metà fra i vicini segnati. Gli stimati vanno al
   centro del volume lungo il raggio se lì c'è il modello e non è lontano; naso e punte restano dove li mette la bambola.
   Senza bambola restano solo i clic.
5. **Salvataggio**: voce «scheletro_foto» (stesso formato delle foto, metodo «segnato»; i punti cliccati hanno `segnato`,
   gli altri `stimato: "dalla bambola"`), firma con base, punti segnati e bambola. Lo scheletro ritoccato riparte da qui
   senza i ritocchi di prima (i clic sono la verità nuova). Mancano testa o anche → BD-0022.
6. **Quando le foto non trovano la figura** (BD-0017) la barretta si apre da sola.
7. **Miglioramenti rispetto al cantiere**: conti puri e provati fuori dalla pagina; il salvataggio controllato dal programma;
   i punti di superficie (naso, punte) non vengono tirati dentro il volume.

## Fatto quando

- Prove pure: ordine, bambola portata sui clic (un modello girato di 90°, più grande e spostato: punti stimati al posto
  giusto), gomito e ginocchio a metà, senza bambola solo i clic.
- Prove del Banco: voce salvata col metodo, catena, errori (mancano le anche, punto sconosciuto, numero non valido).
- Prova nella finestra (`prove/segna-finestra.cjs`) sull'orco: clic sul vuoto rifiutato, Indietro, Salta, ✓ Fatto spento
  finché mancano testa e anche, scheletro di 16 punti in bozza.

## Fuori (per ora)

- Mani e dita (pezzo seguente).
