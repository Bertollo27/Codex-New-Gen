# Specifica 025: lo spezzato dei pezzi, due schermate in «2 · Zone e pezzi»

**Da**: Nico, 24/12/2026 13:59 («toglierei la divisione per zone dato che a volte dei gruppi sconfinano da una zona
all'altra; farei più un esploso dei vari pezzi che quando selezionati si mettono al posto originale») e 14:47, dopo il
primo esploso (0.17.0): «volevo meno cose a schermo e più chiarezza grafica e tu ne hai aggiunte»; due schermate, la
prima pulita e comprensibile a occhio, la seconda con tutto il resto. Niente demo, direttamente nel programma.

## Cosa entra

1. **Due schermate**, con l'interruttore «🧩 Pezzi | 🛠 Strumenti» in cima al pannello destro; si ricorda l'ultima
   (localStorage `banco.schermataPezzi`, di base Pezzi). I dati sono gli stessi: cambiare schermata non cambia niente.
2. **Pezzi, al centro**: la sagoma del modello intero, grigia e in mezza trasparenza (si vede solo la pelle davanti:
   prima la profondità, poi il velo). Ogni pezzo spento sta in una casella accanto alla sagoma, a grandezza vera e con
   la sua texture: dal lato dove sta sul modello, in colonne che vanno verso fuori, ognuno il più possibile alla sua
   altezza; le caselle non si toccano mai fra loro né con la sagoma. Le colonne si allungano quanto serve perché il
   tutto abbia la forma della vista (decine di pezzi non diventano una striscia). Un gruppo salvato ha una casella sola
   e si sposta tutto insieme. Niente pavimento, niente colori delle zone.
3. **Accendere**: clic su un pezzo (nella sua casella, sulla sagoma dove sta, o nella sua riga dell'elenco) → torna al
   suo posto dentro la sagoma; un altro clic lo stacca. Il mouse sopra un pezzo lo mette in luce (velo dorato) insieme
   alla sua riga, e viceversa. Più pezzi accesi insieme = il gruppo che si sta facendo.
4. **Pezzi, a sinistra** (al posto del disegno della bambola): i gruppi salvati, poi i pezzi liberi dall'alto in basso
   del modello; casella «cerca» dai 12 elementi in su.
5. **Pezzi, a destra**: una riga di guida; il riquadro del gruppo (nome, «✓ Salva il gruppo», «Spegni tutti»); un gruppo
   salvato si riapre col clic: ogni pezzo acceso o spento entra o esce subito (si salva da solo), «✓ Chiudi il gruppo»
   lo rimanda nella sua casella, «Sciogli il gruppo», le proposte del riconoscitore (specifica 024).
6. **Rifinisci** (prima e dopo il salvataggio): 👆 Scegli (di base), 🖌 Pennello, 🧽 Gomma, 🎯 Colore, 〰 Riga,
   🔳 Fino ai margini, raggio e palette come negli Strumenti; «＋ Aggiungi al gruppo» mette la scelta azzurra nel pezzo
   acceso che tocca di più (punti in comune), o in un pezzo nuovo acceso se non ne tocca nessuno («＋ Pezzo nuovo»
   senza pezzi accesi); «− Togli dal gruppo» stacca dai pezzi accesi i triangoli scelti e ne fa un pezzo libero.
   Un triangolo sta sempre in un pezzo solo. ↶ ↷ come Ctrl+Z e Ctrl+Y.
7. **✓ Divisione finita**: conferma la divisione di tutto il modello (ogni zona che ha pezzi) e scrive il modello a
   livelli; «↺ Riapri la divisione» la riapre.
8. **Strumenti**: tutto quello che c'era (disegno con le zone come filtro, elenco dei pezzi con materiale, gruppo e tag,
   🧩 Componi, ritocco, vista, pattern), tranne il «💥 Esploso» della 0.17.0, sostituito dai Pezzi.

## Dati

Nessun campo nuovo: zone, `insiemi`, `confermate`, `corpi_extra` di zone-colore/1 restano come sono. I pezzi nati dalla
rifinitura hanno la zona del corpo del pezzo da cui prendono i triangoli.

## Fatto quando

- Prove (`test/esploso.test.ts`): caselle che non si toccano con 5, 30 e 90 pezzi; lato e altezza; acceso al suo posto;
  gruppo in una casella; pezzo spento del gruppo aperto nella casella del gruppo; puntamento su pezzo staccato e sagoma;
  il pezzo che riceve la rifinitura.
- Prova nella finestra (`prove/pezzi-finestra.cjs`) su Bloodrend e Ivorae, con le foto.

## Correzioni 0.19.1 (Nico 24/12 15:59-16:06, sul portatile)

- **Riga nei Pezzi**: il clic con 🎯 Colore, 〰 Riga e 🔳 Fino ai margini accendeva i pezzi (il «🧩 Componi» degli Strumenti
  restava attivo); ora nei Pezzi si accende solo con 👆 Scegli. Con la riga o «fino ai margini» i margini si vedono da soli.
- **Tratto a scatti**: ogni passata del pennello guardava tutti i punti del modello e ridisegnava tutta la scelta
  (22 ms per passata su 1,2 milioni di triangoli). Ora i punti stanno in cubetti, il pennello guarda solo i vicini e
  della scelta azzurra cambiano solo i triangoli toccati (0,1 ms); una passata al fotogramma, coi passi in mezzo se il
  mouse corre (`src/colore/selezione.ts`: `indiceSpaziale`, `pennellaVeloce`, `triangoliDiPunto`; `test/pennello.test.ts`).
- **Elenco**: un pezzo che sta in un gruppo si vede solo come gruppo; quelli del gruppo aperto stanno rientrati sotto di
  lui (un clic ne toglie uno, che torna fra i liberi). Prova `prove/pezzi-tratto-finestra.cjs`.

## Zoom a barra 0.19.2 (Nico 24/12 16:20: «vorrei avere lo zoom a barra»)

Una barra sottile sul lato destro della vista, in tutte le fasi (Pezzi compresi), dalla base comune
(`comune/src/pagina/zoom.ts`, vale per tutti i banchi). Va insieme alla rotella e a ogni spostamento della camera.
Prove: `../comune/test/zoom.test.ts`, `prove/zoom-finestra.cjs`.

## Micropezzi 0.20.0 (Nico 24/12: «una dimensione minima sotto la quale il micropezzo va in automatico nel gruppo più prevalente che lo circonda»)

- Entrando in «2 · Zone e pezzi», le isole dei pezzi della scansione più piccole della soglia passano al pezzo vicino con
  cui condividono più lato (`src/colore/micropezzi.ts`). Lo fa una volta per modello e per soglia (segno
  `micropezzi:<lato>` fra le applicate), e si annulla con «↶ Annulla».
- Soglia in `regole/micropezzi.json` («lato», in frazione dell'altezza del modello; 0 = spento), ritoccabile per un PC
  con localStorage `banco.micropezzi`.
- Si toccano solo i pezzi intatti della scansione (`pezzoIntatto`): confermati, raggruppati o ritoccati restano
  identici. Le isole staccate da tutti restano.
- La regola sta solo nel Banco: col thread del riconoscitore è deciso che il riconoscitore dà la proposta grezza.
- Studio sui 34 modelli (pc2, 24/12, `src/strumenti/micropezzi.ts`): a 0,5 cm si uniscono dall'1 al 4% dei
  triangoli, e le righe lunghe del riconoscitore restano. Prova `prove/micropezzi-finestra.cjs`.

## 0.20.1 (Nico 24/12 17:19)

- La riga «non si attiva»: sul portatile girava ancora la 0.19.0 (la correzione è nella 0.19.1). Riprovata sulla 0.20.0
  nei Pezzi, in un gruppo aperto, dopo il pennello e negli Strumenti (`prove/pezzi-tratto-finestra.cjs`). Un clic con
  un attrezzo su un pezzo staccato ora dice di accenderlo (prima non succedeva niente).
- La rotella va a passo fisso, sempre quello più veloce: prima sulla vista andava lo zoom dell'orbita (5% a scatto,
  più piano), sulla barra il passo della barra (circa 19%). Ora tutte e due usano il passo della barra
  (`passoRotella` in comune), che non accelera se giri in fretta.
- Quando la versione nuova è pronta, ogni pagina mostra in basso a destra «⬆ … pronto: si mette quando chiudi il
  programma» (comune `codiceAvvisoPronta`), così non si prova una correzione che non c'è ancora.
