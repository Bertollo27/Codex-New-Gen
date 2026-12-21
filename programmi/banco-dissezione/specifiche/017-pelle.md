# Specifica 017: pelle anatomica (fase «2 · Strati»)

**Da**: Nico, 19/12/2026 19:53 (la bambola fa da scheletro, sopra una pelle con muscoli e grasso: MakeHuman CC0), 20:23-20:40
(cursori morfologici e ricette composte), 21:18 (adatta coi cursori), 23:05 (regola delle coppie anche per la pelle),
20/12 01:44 (la pelle non deve MAI uscire dal disegno), 05:06 (dietro «✓ Approva il manichino»); 21/12 00:56 («procedi con
tutto, regole di miglioramento»).

## Cosa entra

1. **Il corpo**: `corpi/pelle-mh-donna.json` (MakeHuman, CC0, femmina giovane media, 13 380 punti, 16 pezzi, 27 cursori
   meno/più e 5 ricette), copiato dal cantiere e servito dal programma (`corpi/LEGGIMI.md` col credito).
2. **Posa** (funzioni pure, `src/pelle/pelle.ts`): ogni pezzo della pelle segue lo scheletro del modello (ancora sul punto,
   allungato e girato come l'osso, regola delle coppie); i punti mescolano tre pezzi coi pesi di MakeHuman.
3. **Cursori e ricette**: valore finale = cursore + Σ peso × ricetta, tetto ±1,5. I cursori di lunghezza restano fermi:
   le lunghezze le dà lo scheletro.
4. **⚖ Adatta coi pezzi**: grossezza e spostamento per pezzo come la bambola (stessa misura `misuraPezzo` e lo stesso
   affinamento `affina` della grossezza), mani come l'avambraccio, vita non più grossa della media di bacino e petto.
5. **⚖ Adatta coi cursori**: ogni pezzo al centro del suo volume, poi minimi quadrati sui cursori liberi (6 giri) perché la
   pelle tocchi il modello dove è pelle o aderente.
6. **Tieni nel disegno**: per ogni punto si guarda il modello lungo la normale; dove esce si sgonfia fino a 3 mm dentro,
   sotto un vestito aderente si gonfia; spinte lisciate a campana (3 cm). Mani escluse.
7. **Nel fascicolo**: voce «pelle» (`pelle-banco/1`: pelle usata, cursori, ricette, grossezza per pezzo, regole del
   disegno, spostamento per punto in decimi di millimetro, esito), dietro «✓ Approva il manichino». La calcola la pagina,
   il programma la controlla e la salva.
8. **Da sola**: approvato il manichino, la pagina adatta coi cursori, tiene nel disegno e salva. Un cursore si vede mentre
   lo muovi; quando lo lasci la pelle torna nel disegno e si salva.
9. **Miglioramenti rispetto al cantiere**: la pelle nel fascicolo con la firma (nel cantiere in IndexedDB); misura e
   affinamento sono quelli della grossezza della bambola, non una copia; un pezzo che non si misura resta della sua
   grossezza invece di sparire dall'affinamento.

## Fatto quando

- Prove pure: file rotto rifiutato; ricette col tetto; dentro un modello che è la pelle stessa braccia e gambe restano
  della loro grossezza; una pelle più grassa del modello torna dentro; andata e ritorno dal testo del fascicolo; forme
  rotte rifiutate.
- Prova del Banco: la voce «pelle» sta dietro il manichino.
- Prova nella finestra (`prove/pelle-finestra.cjs`) sull'orco: pelle da sola dopo l'approvazione, punti fuori in calo, una
  ricetta si salva e si ritrova riaprendo; nessun errore.

## Fuori (per ora)

- Strati misurati dalla pelle invece che dalla bambola.
- Pelle maschile (MakeHuman ha solo la femminile nel file del cantiere).
- «Colori veri» e muscoli nostri come dettaglio.
