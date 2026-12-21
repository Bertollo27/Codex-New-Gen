# Scheda: fase Colore (basi)

**Cosa fa.** Nico divide il modello in zone (armatura, tessuto, pelle…) partendo dai colori della texture, con pochi
gesti ripetibili. Specifica 005.

**Come è fatto.**
- `src/colore/` (funzioni pure, provate senza finestra): `superficie.ts` (punti saldati e vicini), `lab.ts`,
  `selezione.ts` (per colore, Cola, pennello, triangoli presi), `bitset.ts`, `forme.ts`; `zone.ts` (solo programma)
  controlla e salva la voce `colore`.
- `src/pagina/colori.ts` legge la texture; `vista-colore.ts` disegna scelta, zone, zone nascoste, confronto e lente;
  `colore.ts` è il pannello (gesti). Il puntamento usa un indice BVH (`three-mesh-bvh` 0.10.1, MIT) che non cambia
  l'ordine dei triangoli.

**Misure (21/12/2026, container, scheda video software).** Aurencast (3,1 milioni di triangoli, texture 8192):
apertura e preparazione 9-10 s, di cui saldatura 1,1 s (1,55 milioni di punti) e lettura della texture 3,9 s (quasi
tutta per portare l'immagine dalla scheda video: sul pc2 da misurare); scelta di un colore 77 ms, con Cola 171 ms;
riapertura col modello già preparato 2,3 s. Il disegno nel container è lento (scheda video software).

**Limiti.** La texture si legge a 2048 px di lato al massimo. Una zona si salva come triangoli del file: se il file del
modello cambia (altro numero di triangoli) le zone non si caricano e il programma lo dice.

**Prove.** `test/colore.test.ts` (8) e `prove/colore-finestra.cjs` (nella finestra, a parte).
