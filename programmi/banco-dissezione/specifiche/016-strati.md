# Specifica 016: strati e gusci (fase «2 · Strati»)

**Da**: Nico, 19/12/2026 19:36 (mappa degli strati: distanza dalla pelle della bambola), 23:08 (gusci: ogni strato diviso
in pezzi interi col nome della zona), 20/12 01:38 (fase propria: solo il modello e i suoi strati, Livelli per strato),
03:12 (strati e gusci salvati per modello), 05:06 (catena a cancelli: strati dopo «✓ Approva il manichino»); 21/12 00:56
(«procedi con tutto, regole di miglioramento»).

## Cosa entra

1. **Misura** (funzioni pure, `src/strati/strati.ts`): per ogni punto saldato del modello la distanza con segno dal
   vertice più vicino della bambola montata (lungo la sua normale, entro 6 cm, se no «largo»); strati dentro (< −1 cm),
   pelle (< 1,5 cm), aderente (< 4 cm), imbottito o armatura (< 10 cm), largo o accessorio. Ogni triangolo va nello strato
   della maggioranza dei suoi punti (a parità il più interno). Percentuali per strato e per gruppo della bambola.
2. **Gusci**: triangoli dello stesso strato che si toccano (punti saldati); nome «strato · zona» dalla zona della bambola
   più votata, o «vicino a» l'osso più vicino; sotto i 600 triangoli nei «frammenti» del loro strato.
3. **Nel fascicolo**: voci «strati» (`strati-banco/1`: un byte per triangolo, distanza per punto in decimi di millimetro,
   zona per punto) e «gusci» (`gusci-banco/1`: due byte per triangolo, elenco dei gusci con «acceso»), dietro il cancello
   «✓ Approva il manichino». Le misura la pagina (ha i triangoli e la bambola), il programma le controlla e le salva.
4. **Da sole**: approvato il manichino, la pagina misura e fa salvare strati e gusci; un ritocco dello scheletro li
   riporta dietro il cancello.
5. **Fase «2 · Strati»**: solo il modello coi colori dei gusci (tinta dello strato); per strato interruttore, percentuale e
   numero di gusci; dentro, ogni guscio con il suo interruttore. Spenti, i triangoli spariscono e si vede sotto (si
   ricorda: voce «gusci»). «↻ Ricalcola strati e gusci».
6. **Miglioramenti rispetto al cantiere**: strati e gusci nel fascicolo con la firma (nel cantiere nel browser, con una
   firma propria); le distanze restano per punto (servono alle isometriche) e non si ricalcolano a ogni apertura.

## Fatto quando

- Prove pure: la bambola stessa è tutta pelle, un oggetto lontano è largo e prende «vicino a»; i frammenti; ogni triangolo
  nel guscio del suo strato; andata e ritorno dal testo del fascicolo; formato rotto rifiutato.
- Prove del Banco: strati dietro il manichino, gusci dietro gli strati, un ritocco dello scheletro li richiude.
- Prova nella finestra (`prove/strati-finestra.cjs`) sull'orco: dopo «✓ Approva il manichino» strati e gusci in 0,4 s;
  spento lo strato largo si vede sotto; riaperto il modello resta spento; nessun errore.

## Fuori (per ora)

- Misura dalla pelle anatomica invece che dalla bambola (pezzo della pelle).
- «Colori veri» (la texture sui gusci) e il corpo stimato opaco sotto.
- Curve di livello (isometriche): pezzo a sé.
