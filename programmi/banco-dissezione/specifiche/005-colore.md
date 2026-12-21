# Specifica 005: fase Colore, basi

**Da**: Nico, 20/12/2026 02:57-04:06 (cantiere: «dividere armatura, tessuto e pelle con pochi gesti partendo dal colore
della texture», fase «0 · Colore» che si apre dopo l'import, zone nascondibili), 07:20 (puntamento veloce), 23:49
(confronto con la texture originale: asse da trascinare e cerchio sul cursore); 21/12 00:56 (via al definitivo).

## Cosa entra

1. **Fasi**: a destra «0 · Colore» (si apre per prima) e «1 · Punti» (lo scheletro). Nella fase Colore si vede solo il
   modello; lo scheletro e le fette tornano nella fase Punti.
2. **Vista**: texture del modello, argilla scura, terracotta. «◐ Originale» accende insieme l'asse da trascinare (a
   sinistra la texture vera) e il cerchio sul cursore (30-240 px) che mostra la texture vera; «🔍 Lente» ingrandisce
   accanto al cursore (×1,5-10).
3. **Superficie**: i vertici nello stesso posto (entro 0,2 mm) diventano un punto solo; il colore di ogni punto è la
   media della luce dei suoi angoli letta dalla texture (al massimo 2048 px di lato), poi in Lab.
4. **🎯 Colore**: clic sul modello = centro; i punti entro il raggio ΔE si illuminano in giallo. Palette a*b* e barra
   della luminosità attorno al centro (clic = sposta il centro, rotella = raggio). «💧 Cola» allarga sui vicini finché
   il colore non salta oltre il «salto». «+ Aggiungi alla scelta» / «− Togli».
5. **🖌 Pennello / 🧽 Gomma** (raggio 0,2-8 cm) aggiungono o tolgono dalla scelta azzurra; Ctrl+Z annulla l'ultimo gesto.
6. **Zone**: «✓ Registra» con nome e materiale (da taggare, metallo, armatura, legno, osso, tessuto, cuoio, pelle,
   capelli, pietra, gemma, altro): la zona prende i triangoli con almeno 2 angoli nella scelta e ricorda i passi. Ogni
   zona si rinomina, cambia materiale, si spegne (●), si nasconde dal modello (👁), si unisce a un'altra (⊕), torna
   nella scelta (↩) o si toglie (✕).
7. **Salvataggio**: da solo dopo ogni cambio, voce `colore` del fascicolo (formato `zone-colore/1`: numero di
   triangoli e per ogni zona un bit per triangolo, nell'ordine dei triangoli del file). Il programma controlla forma,
   nomi, materiali e lunghezze prima di scrivere. Riaprendo il modello le zone tornano (anche quelle nascoste).

Restano per il pezzo 3b: pattern, margini e «Fino ai margini», «Linea», «Prendi dalla fetta».

## Fatto quando

- Prove su forme note: saldatura (anche 1 milione di triangoli in meno di 3 s), Lab, per colore con e senza Cola,
  pennello e gomma, triangoli presi, bit per triangolo, salvataggio ed errori.
- Prova nella finestra vera su un modello con texture che non sia Harley (`prove/colore-finestra.cjs`, Aurencast):
  scelta, Cola, pennello, annulla, registra, nascondi, confronto, riapertura con le zone.
