# Scheda: scheletro dalle foto

**Cosa fa.** Trova 16 punti del corpo di un modello umanoide (naso, cima, spalle, gomiti, polsi, anche, ginocchia,
caviglie, punte dei piedi) dalle foto del modello, come la motion capture di un video. Specifica 003.

**Come è fatto.**
- `src/officina/` (finestra nascosta, scheda video): foto e riconoscitore delle pose. Restituisce solo dati grezzi.
- `src/scheletro/triangola.ts` (funzioni pure): raggi, incrocio pesato, scarto delle viste sbagliate, cima.
- `src/scheletro/calcolo.ts`: controlla ciò che arriva dall'officina e salva la voce firmata.
- `src/programma/protocollo.ts`: le pagine si servono da `banco://app/` (wasm e modello delle pose con il tipo giusto).

**Misure (21/12/2026, container, scheda video software).** Harley (950 mila triangoli, `harley_queen.gltf`):
16 punti in 14 s; riaprendo il modello lo scheletro si rilegge. Errore contro lo scheletro approvato da Nico: media
5,2 cm, 5,4 cm sui punti che Nico aveva ritoccato (il cantiere: 5,9 cm sugli stessi punti). Peggiori: anca dx 10 cm,
gomito sx 8,6 cm. Il riconoscitore non vedeva Harley di fronte (0°): la regola dei 5° la recupera.

**Limiti.** I punti sono il centro dell'articolazione come lo vede MediaPipe da fuori: su vestiti larghi (gonna,
maniche) sbagliano di più, per questo c'è il ritocco (pezzo 2). I modelli che il riconoscitore non vede si fanno a mano
(«✋ Segna a mano» del cantiere, da portare).

**Prove.** `test/scheletro.test.ts` (6) e `prove/scheletro-vero.cjs` (sul vero, a parte).
