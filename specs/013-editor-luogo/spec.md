# Specifica: Editor del Luogo (battle map dettagliata)

**Da**: Nico, 14/12/2026 (thread «Progettare l'editor del Luogo di NG»), passi F10-F13 del cantiere Luogo (distretto
Mappe). **Demo approvata** il 17/12/2026: https://claude.ai/artifact/48YL2excA1gSg9iDnZJCtn (versione
1797286430-2258). **Stato**: pagina con simulazioni.

## Cosa approva Nico
- **Quattro blocchi** in linguette a destra, con lo stato scritto sotto il nome (14/12, card): **Pianta**
  (obbligata: stanze, muri, porte, finestre, scale, botole, terreno, piani) · **Arredo e oggetti** (automatico per
  tipo di stanza, oggetti della storia, luci, note del master) · **Resa** · **Aggancio** alla Zona. I blocchi sono un
  ordine consigliato e si possono fare in qualunque ordine; un obbligato che manca si segnala, ma non blocca mai.
- In testa a ogni blocco c'è il 🎲 della proposta: Pianta propone da un modello, Arredo riarreda, Resa compone,
  Aggancio propone un lotto. Il 🎲 rifà solo quello che è proposto: quello che il master tocca diventa suo e resta.
- **Pianta = unica verità** (vista, movimento, luce vengono da lei). Una casella è 1,5 m e le misure si scrivono in
  metri. I piani si elencano dall'alto in basso e quello di sotto si vede sbiadito. Una scala o una botola crea da
  sola il suo arrivo sul piano accanto. L'acqua è un velo semitrasparente. Una stanza spostata porta con sé quello
  che contiene.
- **Controllo della pianta**, tenuto sempre aggiornato: stanza senza ingresso, porta fuori dal muro, scala senza
  arrivo, oggetto fuori dalle stanze o davanti a una porta. Il profilo dei controlli è a matrioska: «leggero» o
  «severo» (che segnala anche le stanze strette).
- **Arredo automatico** con ricette per tipo di stanza, in tre profili (Spoglio, Comune, Ricco). «Fissa l'arredo» si
  usa solo dove serve e fa diventare l'arredo del master. ↺ rimette un pezzo nelle mani del programma.
- **Gradi degli oggetti**: fuso (dipinto nel fondo), stati (fermo, cambia o si scopre), libero (si sposta e ha una
  scheda). Un oggetto della storia non può mai essere fuso.
- **Richieste delle quest**, sempre visibili a sinistra (formato PC-QUE4): da posare, incongrue, dubbi, posate, con
  Posa, Scegli la stanza, Mostra, Correggi come chiede e ↗ Passo.
- **Resa**: schizzo o dipinta, giorno o notte (di notte resta buio fuori dal raggio delle luci). Lo stile (rustico,
  cittadino, ricco) sceglie i pavimenti di partenza. I pezzi sono disegnati in bianco e nero dalla libreria di base.
- **Aggancio**: il luogo può agganciarsi a un lotto della Zona, girato di 0°, 90°, 180° o 270°, oppure restare
  staccato (sull'Atlante resta il ● della sua scheda). Si scelgono gli ingressi verso la strada e c'è l'elenco di chi
  usa il luogo. Scegli un punto e Scegli una stanza sono i gesti comuni usati da Scontri e Scene.
- **Vista**: Master o Giocatori (i giocatori non vedono le cose nascoste né le note). Gli strati si possono nascondere
  o bloccare. Indietro annulla. Ci sono Ruota, Specchia, Duplica, Raggruppa ed Elimina, con le scorciatoie della tela
  comune.
- **Icone**: solo quelle trasversali assolute della legenda (14/12); il resto è testo.

## Fuori da qui
- Lo **strato Suono** dentro la Resa resta «da collegare» all'editor del Suono.
- La **scheda del luogo** e il **passo della quest** si aprono nei loro editor: oggi sono «da collegare».
- I lotti della Zona sono d'esempio, finché Zona e Luogo non si scambiano i progetti.
- La resa vera la fa il compositore sul server, una volta sola: oggi la pagina disegna lei i pezzi in bianco e nero.
