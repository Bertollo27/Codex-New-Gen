# Scheda: ✋ Segna a mano

**Cosa fa.** Lo scheletro del modello da pochi clic di Nico nella vista, quando le foto non trovano la figura o non
convincono. Specifica 012.

**Come è fatto.** `src/scheletro/segnati.ts` (funzioni pure: ordine dei punti, bambola portata sui clic),
`src/scheletro/salva-segnato.ts` (Node: controllo e voce «scheletro_foto»), azione `banco.scheletro-segnato`;
`src/pagina/segna.ts` (barretta e clic), `Vista3d.centroLungoRaggio` (centro del volume sotto il clic).

**Dati.** Voce «scheletro_foto» con `parametri.metodo = "segnato"`; i punti cliccati hanno `segnato: true`.

**Misure (21/12, orco nel container).** ✓ Fatto → scheletro pronto in 60 ms; 9 clic e 7 punti stimati dalla bambola,
gambe e braccia al loro posto. Le punte dei piedi stimate possono cadere sotto le scarpe: si ritoccano.

**Prove.** `test/segnati.test.ts` (3) e `prove/segna-finestra.cjs` (i pixel dei clic si prendono da una prima corsa
senza clic: la vista di partenza è sempre la stessa).
