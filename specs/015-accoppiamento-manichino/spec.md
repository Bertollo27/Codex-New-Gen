# Specifica: editor di accoppiamento del manichino

**Da**: Nico, 19/12/2026 23:09 (thread «Progettare il Banco di Dissezione Assistita»): portare allo stadio successivo
l'editor del Banco che accoppia il manichino al modello, col suo metodo e la sua interfaccia. 23:11: **stile delle
schermate di NG**, **rispettare le scelte già prese sui tool**, interfaccia riordinata pensando a **cosa serve in ogni
fase** e mettendo le cose dove aiutano quel passo.
**Demo di riferimento**: Banco di Dissezione, schermata «0 · Punti» (https://claude.ai/artifact/CjZi3vmSsmQ3AQzGeu5JCP).
**Dove**: distretto Mondo 3D, cantiere `creature` (passi F5 «Manichino UAL», F20 «Scheda della creatura»); fuori dal core.
**Stato**: passo 6, pagina con simulazioni (scelta di Nico, card 19/12 23:46). Fatte le fasi 1 Modello, 2 Scheletro e 3 Mani
(pagina `Accoppiamento.tsx`, simulazione `client/src/simulazioni/accoppiamento.ts`, prove `test/accoppiamento-simulazione.test.ts`
e `test/accoppiamento-mani.test.ts`); le fasi 4-6 si accendono una alla volta. Lo scheletro dalle foto è «da collegare» (MediaPipe nel processo vero): oggi si
apre il file dello scheletro (dalle foto o salvato dal Banco) o si mettono i punti a mano.

## Cosa entra (solo ciò che Nico ha già approvato nella demo)

1. **Modello**: apri un modello (.glb/.gltf/.fbx/.obj/.stl; solo forma; >20 m → cm). Vista di base ad **argilla**,
   texture come opzione precaricata.
2. **Scheletro a 19 punti**: dalle foto del modello (7 angoli, MediaPipe Pose, triangolazione), poi ritocchi:
   - selettore universale = **sagoma della bambola** (● pezzi, ◆ punti, filtri), la scheda sotto segue la scelta;
   - punto scelto + clic sul modello = il punto va lì (metà spessore; superficie per naso, sommità, punte dei piedi);
   - maniglia o cursori Sinistra/Su/Avanti ±20 cm dal punto delle foto; «⊙ Al centro del volume» (tasto C);
   - **pannello di precisione a radiografia**: 3 fette (Trasversale, Sagittale, Frontale), zoom a 3 livelli con la
     rotella, Modello/Bambola/Griglia accendibili, sezioni della bambola in azzurro, strumento lento
     (trascino 1/4, cursori ±3 cm, rotella 0,5 mm); «✂ Sezione» automatica, «👁 Guarda lungo l'osso»;
   - telecamera WASD (Q/E ruota, R/F su-giù); linee e punti sempre visibili; pallini a grandezza fissa;
   - **💾 Salva scheletro ufficiale** + bozza automatica a ogni ritocco (all'apertura vince la più recente).
3. **Mani**: punti palmo, nocche, giunti e apici; dita a 3 falangi coi **limiti AAOS**, piega naturale da nocca+punta;
   vista ritagliata sulla mano (taglio spento di base).
4. **Bambola** (RIF-0001 femmina, RIF-0002 v2 maschio): **comparativa** affiancata nella stessa posa e **spezzata a
   catena tarata** dentro il modello (ancore ai punti, lunghezza osso per osso); **taratura della grossezza**
   automatica all'apertura con affinamento; **regola delle coppie**: dei pezzi doppi vale il lato più in proporzione,
   per entrambi i lati. Un solo comando: riga «Bambola» nei Livelli ● piena / ◐ velata / ○ spenta.
5. **Pelle**: pelle MakeHuman (CC0) sullo scheletro, 5 ricette e 27 cursori di base, **⚖ Adatta coi cursori**.
6. **Strati**: mappa con segno dalla pelle (dentro, pelle, aderente, imbottito, largo), % per strato e per pezzo.
7. **Verifica** a schermo intero (Fronte, Lato sx, Alto; radiografia; clic = ingrandimento) con **📌 note a punto**
   salvate per modello.

Tolti e da non riportare (scelte di Nico): lente al cursore, modalità piazzamento, «Piazza il prossimo pezzo»,
vecchia Fase 1 e Fase 3, «Riallinea tutti», «🦴 Spezzato» e «Piazzati» nella scheda, copia sull'altro lato,
orientamento verso il vicino. Il modello originale non è selezionabile in queste fasi.

## Interfaccia per fasi

Una pagina sola, **Officina › Editor › Creature › Accoppiamento**, col bordo dell'Officina e i token del tema guida.
In alto il **filo rosso**: le fasi in fila, la fase in corso, cosa fare, la lista dei passaggi minimi. Ogni fase
accende solo i suoi attrezzi; il resto della pagina non cambia posto.

| Fase | Al centro | Sinistra | Destra | Fatta quando |
|---|---|---|---|---|
| 1 Modello | vista 3D | elenco modelli, «Apri» | misure, unità, argilla/texture | il modello è in scala |
| 2 Scheletro | vista 3D coi 19 punti | **sagoma** (punti ◆) | **precisione** del punto scelto | scheletro ufficiale salvato |
| 3 Mani | vista ritagliata sulla mano | sagoma della mano | precisione + limiti delle dita | mani salvate |
| 4 Bambola | modello + bambola spezzata, comparativa accanto | sagoma (pezzi ●) | grossezza, coppie, scarti per pezzo | scarti sotto soglia |
| 5 Pelle | modello + pelle | ricette | 27 cursori, «Adatta» | pelle adattata |
| 6 Strati | modello colorato per strato | legenda | % per strato e per pezzo | mappa salvata |

Sempre presenti, allo stesso posto in tutte le fasi: **Livelli** (in basso a sinistra), **⛶ Verifica** con le note
(in alto a destra), Annulla/Ripeti e il registro delle azioni. Si torna a una fase già fatta in ogni momento.

## Dati (forme provvisorie in `moduli/mondo-3d/forme/`, CA11)
`Scheletro` (19 punti + mani, origine foto/ritocco), `Accoppiamento` (modello, bambola RIF, pezzo → posa, grossezza,
lato scelto), `Pelle` (ricetta, cursori), `MappaStrati` (per strato e per pezzo), `NotaPunto`. Codici fissi, file per
modello in `dati/mondo-3d/accoppiamenti/<modello>/`.

## Azioni (per nome, prima simulate in `client/src/simulazioni/`)
`mondo3d.accoppia.modello.apri`, `.scheletro.dalleFoto`, `.scheletro.salva`, `.mani.salva`, `.bambola.monta`,
`.pelle.adatta`, `.strati.calcola`, `.nota.salva`. Nel processo vero: geometria in Node; MediaPipe come programma
esterno dal centralino col suo manifesto.

## Compiti (in ordine)
1. ✓ Ossatura: filo rosso, tre colonne, Livelli, Verifica con note, Annulla/Ripeti (tetto 50).
2. ✓ Fase 1 Modello: .glb/.gltf con i dati dentro, nodi e trasformazioni, metri (>20 m = cm), argilla.
3. ✓ Fase 2 Scheletro: sagoma ◆, clic a metà spessore o in superficie, maniglia, cursori ±20 cm, ⊙ al centro (C),
   radiografia a 3 fette con zoom, 👁 lungo l'osso, salva ufficiale + bozza automatica, esporta.
4. ✓ Fase 3 Mani: 21 punti per mano (palmo; nocca, 2° e 3° giunto, punta per dito). «✋ Mano» stima i punti che mancano
   dalla MANO TIPO (proporzioni anatomiche medie nostre, H = 0,74 dell'avambraccio) orientata sulla mano del modello oltre
   il polso (baricentro e spessore più sottile), punte agganciate al modello, palmo girato se le punte cadono sul dorso;
   e ritaglia la vista sulla mano. Messi nocca e punta, i giunti stimati si piegano da soli nella piega più naturale dentro
   i limiti AAOS (3° = 2/3 del 2°); un giunto spostato a mano comanda; pollice libero (Banco v 1797727322-350f). ⊙ = centro
   dello spessore dorso-palmo, punta del dito = superficie. Zoom radiografia 6/10/16 cm. Salvate con lo scheletro ufficiale
   (firma dei punti: un ritocco dopo il salvataggio chiede di salvare di nuovo). La mano della bambola RIF-0001 arriva con
   la fase 4.
5. Fase 4 Bambola: RIF-0001/RIF-0002 v2 dai riferimenti, comparativa, catena tarata, grossezza, regola delle coppie.
6. Fase 5 Pelle: pelle MakeHuman (CC0) con cursori e ricette, «Adatta coi cursori».
7. Fase 6 Strati: mappa con segno dalla pelle, % per strato e per pezzo.
Ogni compito è finito quando la fase funziona in pagina su Harley, con le sue prove nella simulazione.

## Fuori da qui
Modello → Catalogo del Banco (gruppi, tagli, archetipo); scomposizione SAM 2; video-to-motion.
