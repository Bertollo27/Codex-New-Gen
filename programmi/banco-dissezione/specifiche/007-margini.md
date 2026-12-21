# Specifica 007: margini

**Da**: Nico, 20/12/2026 04:06 (cantiere: «🪣 Fino ai margini», «〰 Linea»), 05:07-05:08 (margini sempre, calcolati per
ogni modello: confini fra famiglie di pattern e pieghe forti); 21/12 00:56 («procedi con tutto, regole di
miglioramento»).

## Cosa entra

1. **Pieghe della forma**: normali dei punti saldati lisciate 15 volte, poi per ogni punto l'angolo più forte verso i
   vicini. Si calcolano una volta per modello e si salvano (voce `pieghe`, formato `pieghe-banco/1`: un byte per punto,
   0-255 = 0-180°).
2. **Margini**: un byte per punto coi motivi a bit (1 famiglia, 2 colore, 4 piega). Fra due famiglie di pattern si segna
   un lato solo (linea sottile); senza famiglie conta il salto di colore (ΔE 25, la chiarezza a metà); una zona
   registrata conta come famiglia a sé, così le passa sempre attorno un margine. Si rifanno in un attimo da pieghe,
   famiglie e colori a ogni cambio delle famiglie: non si salvano.
3. **Soglia delle pieghe**: base quella del cantiere (52°); cursore «Pieghe oltre» accanto a «✏ Margini», ricordato
   dal programma. Sulle maglie fitte le normali lisciate smorzano molto (una lamina piegata a 170° arriva a 34°): con
   la soglia del cantiere le pieghe contano solo sulle forme a pochi triangoli. Va abbassata a mano dove serve.
4. **Strumenti**: «✏ Margini» li mostra in fucsia; «🪣 Fino ai margini» si allarga dal clic senza passare i margini e
   finché il colore resta entro il raggio della palette (chiarezza a un quarto); «〰 Linea» prende la linea di margine
   più vicina (entro 6 anelli) e tutta quella collegata; «💧 Cola» si ferma ai margini con «✏ Ferma ai margini»
   (acceso di base). Il risultato è giallo: «+ Aggiungi» lo porta nella scelta, e il passo si registra con lo
   strumento usato.
5. **Cantiere**: le voci `pattern` e `margini` del cantiere restano col loro formato (entrano ed escono col
   `.banco.json`); il cantiere disegnava i margini su un'immagine della texture, qui stanno sui punti.

## Fatto quando

- Prove su forme note: piano piatto, pieghe crescenti con l'angolo, soglia, margini fra famiglie, da colore e attorno a
  una zona, «Fino ai margini», «Linea», «Cola» che si ferma, salvataggio delle pieghe ed errori.
- Prova nella finestra su Aurencast (`prove/margini-finestra.cjs`).
