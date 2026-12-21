# Specifica 018: curve di livello (fase «2 · Strati»)

**Da**: Nico, 20/12/2026 02:05 («analisi isometrica»: linee di distanza dal corpo che fanno leggere bombature e pieghe),
05:07-05:08 (isometriche sempre, dietro «✓ Approva il manichino»); 21/12 00:56 («procedi con tutto, regole di miglioramento»).

## Cosa entra

1. **Linee**: sul modello della fase Strati una linea ogni «passo» di distanza dal corpo (bambola montata), più marcata
   ogni 5; nessuna linea dove il corpo è lontano. Passo da 1 a 10 mm, 3 mm di base, si ricorda.
2. **Colore**: scorre con la distanza; la rampa nasce dalle soglie degli strati (`src/strati/curve.ts`), così il colore di
   una linea è quello dello strato in cui sta.
3. **«〰 Curve di livello»**: accende e spegne le linee sul modello dei gusci (si ricorda); i gusci spenti restano spenti.
4. **Miglioramenti rispetto al cantiere**: niente voce «isometriche» nella catena: le curve usano le distanze per punto
   già salvate nella voce «strati», quindi non si calcolano né si salvano due volte (tolta da `catena.json`, mai scritta);
   rampa e soglie degli strati non possono più divergere.

## Fatto quando

- Prove pure: ogni angolo prende la distanza del suo punto saldato; la rampa ha il colore di ogni strato nella sua fascia
  e scorre senza salti; passo nei limiti; il programma grafico porta tutti i nodi della rampa.
- Prova nella finestra (`prove/curve-finestra.cjs`) sull'orco: curve accese in meno di 0,1 s dopo gli strati, passo a 6 mm,
  riaperto il modello restano accese a 6 mm; nessun errore.

## Fuori (per ora)

- Curve misurate dalla pelle anatomica invece che dalla bambola (insieme agli strati dalla pelle).
