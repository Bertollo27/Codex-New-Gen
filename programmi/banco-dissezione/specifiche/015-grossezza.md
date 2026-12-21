# Specifica 015: la taratura della grossezza

**Da**: Nico, 19/12/2026 19:36-19:55 (la bambola è proporzionata ma non grossa quanto il modello: diametri su tre fette,
5° percentile, il busto a blocco, il petto solo da fianco a fianco, affinamento dove la bambola esce), 23:04 (regola delle
coppie anche per la grossezza); 20/12 05:06 (spezzato e grossezza solo con lo scheletro ufficiale); 21/12 00:56 («procedi
con tutto, regole di miglioramento»).

## Cosa entra

1. **Misura** (funzioni pure, `src/bambola/grossezza.ts`, `taraGrossezza`): per ogni pezzo grosso (bacino, vita, petto,
   testa, braccio, avambraccio, coscia, stinco, piede) tre fette di traverso all'osso dentro il pezzo della bambola, 12
   diametri per fetta, rapporto modello/bambola; fattore = 5° percentile (il corpo sta DENTRO il modello in tutte le
   direzioni; il vestito può solo aggiungere). Busto misurato a blocco; petto solo da fianco a fianco (il seno allunga il
   davanti). Spostamento verso il centro del modello dalle direzioni strette (al più 6 cm a fetta).
2. **Vicinato**: pezzi senza misure dai vicini (o dalla mediana del corpo); spalle, gomiti, polsi, mani, ginocchia dal più
   stretto dei vicini; piede non più grosso dello stinco; vita non più grossa della media di bacino e petto.
3. **Affinamento** (3 giri): dove la bambola esce dal modello il pezzo si sposta dentro o si sfina (al più del 15% a giro).
4. **Coppie**: i due lati prendono la grossezza del lato più vicino alla mediana del corpo; lo spostamento resta di
   ciascuno.
5. **Nella pagina**: quando lo spezzato serve (scheletro ufficiale, bambola letta) la pagina misura con i triangoli del
   modello e passa la grossezza a `banco.spezzato`, che la controlla (0,5-1,6; 10 cm) e la firma nella voce «spezzato».
   «⚖ Ritara la grossezza» rimisura e rimonta. Se la misura fallisce, la bambola si monta senza grossezza, con un avviso.
6. **Miglioramenti rispetto al cantiere**: il modello si rimisura dal suo centro dopo aver trovato lo spostamento (nel
   cantiere un pezzo spostato sembrava più stretto: 0,99 invece di 1,2 nella prova); i tetti di vicinato valgono anche dopo
   affinamento e simmetria (nel cantiere un gomito restava grosso quando il braccio si sfinava, e usciva dal modello); la
   grossezza è un ingresso firmato dello spezzato, non uno stato della pagina.

## Fatto quando

- Prove pure: un modello grosso 1,3 volte la bambola dà 1,3 a ogni pezzo dritto; un pezzo spostato dà spostamento e
  grossezza giusti; vicini, sfere, piede, vita e coppie; senza modello nessun pezzo si misura; dopo affinamento e simmetria
  nessuna sfera supera i vicini.
- Prova nella finestra (`prove/grossezza-finestra.cjs`) sull'orco: dopo «✓ Scheletro ufficiale» misura e montaggio in circa
  1,2 s, grossezza nella voce «spezzato», «⚖ Ritara la grossezza» rimonta in circa 1 s, nessun errore.

## Fuori (per ora)

- La grossezza delle dita.
- Testa e piede sulla bambola finta delle prove (ossa di sbieco sugli spigoli delle scatole): si misurano ma non si
  confrontano; il controllo vero è sulle bambole RIF nella finestra.
