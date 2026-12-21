# Scheda: interfaccia un passo alla volta

**Cosa fa.** Quattro passi in alto, libreria a scomparsa, disegno di riferimento a lato; nello Scheletro si sceglie il
punto sul disegno e lo si piazza col clic sul modello. Specifica 019.

**Come è fatto.** `src/pagina/disegno.ts` (solo disegno: posizioni dei punti sulla bambola e sulla mano ingrandita,
schermate), `src/pagina/pagina.ts` (passi, libreria, legami fra disegno e pannello), `src/pagina/scheletro.ts` (`piazza`,
proposta del centro), `src/pagina/vista3d.ts` (clic sul modello, doppio clic che centra, pallina bianca).

**Dati.** Nessuna voce nuova: i punti piazzati sono ritocchi della voce «scheletro». Passo e schermata aperti nelle
impostazioni della pagina (`banco.fase`, `banco.schermata`).

**Misure (21/12, orco nel container).** Piazzamento col clic 50 ms; proposta del centro calcolata quando il punto si ferma.

**Prove.** `prove/disegno-finestra.cjs`.
