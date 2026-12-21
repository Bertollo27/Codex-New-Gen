# Specifica 004: ritocco dello scheletro

**Da**: Nico, 19/12/2026 14:40-14:57 (cantiere: cursori Sinistra/Su/Avanti ±20 cm, maniglia), 15:13-15:22 (fette «come
in una TAC», centro del volume), 20/12 05:06 (catena a cancelli: un ritocco riporta lo scheletro a bozza), 20/12 22:00
(sensibilità del cursore nelle fette: base 0,5, regolatore, Maiusc 1:1, Alt ¼); 21/12 00:56 (via al definitivo).

## Cosa entra

1. **Partenza**: dopo le foto lo scheletro parte dai loro punti (`daFoto`). Se le foto si rifanno, i punti già
   ritoccati restano dove li ha messi Nico; gli altri seguono le foto nuove.
2. **Scelta**: clic su un punto nel modello o sul suo nome nell'elenco; Esc lo lascia.
3. **Spostamento**: maniglia a tre assi nella vista; cursori Sinistra/Su/Avanti ±20 cm rispetto al punto delle foto
   (rotella 1 mm, Maiusc 1 cm); trascinamento nelle tre fette (traverso all'osso, sagittale, frontale) con la
   sensibilità del regolatore «🖱» (0,1-1, base 0,5, salvata; Maiusc segue il mouse 1:1, Alt un quarto).
4. **Centro del volume** (pulsante o tasto C): nella fetta di traverso all'osso il punto va al baricentro dell'anello
   più piccolo che lo contiene (il braccio, non la manica); se non è dentro niente, del più vicino; nulla oltre 15 cm.
   Non vale per naso, cima e punte dei piedi (stanno sulla superficie).
5. **Annulla** (Ctrl+Z) e «Torna al punto delle foto».
6. **Salvataggio**: un secondo dopo l'ultimo gesto, voce `scheletro` (dopo `scheletro_foto`), versione `1`. Il
   programma controlla i punti (forma, al massimo 50 cm dal punto delle foto).
7. **Ufficiale**: «✓ Scheletro ufficiale» salva e approva (`scheletro_ufficiale`): si apre il cancello di «Spezzato e
   grossezza». Un ritocco dopo cambia la firma: lo scheletro torna bozza e il cancello si richiude da solo.

## Fatto quando

- Prove su forme note: sezione di un tubo (area giusta), braccio dentro una manica larga (centro del braccio entro
  2 mm), assi delle fette perpendicolari, triangoli vicini anche se lunghi.
- Salvataggio, approvazione e ritorno a bozza col cancello; ritocchi che sopravvivono alle foto rifatte; errori.
- Prova nella finestra vera su un modello che non sia Harley (Nico 21/12 01:12): scelta, cursori, C, Ctrl+Z,
  ufficiale, bozza dopo un ritocco, riapertura.
