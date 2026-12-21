# Scheda: margini

**Cosa fa.** Trova le linee dove cambia la pittura o la forma, e ci appoggia «🪣 Fino ai margini», «〰 Linea» e «💧 Cola».
Specifica 007.

**Come è fatto.** `src/colore/margini.ts` (funzioni pure: pieghe, margini, fino ai margini, linea); `src/colore/zone.ts`
controlla e salva la voce `pieghe`; `src/pagina/margini.ts` tiene pieghe e margini del modello aperto;
`src/pagina/colore.ts` ha gli strumenti; `src/pagina/vista-colore.ts` li disegna.

**Misure (21/12/2026, container, scheda video software).** Aurencast (1,55 milioni di punti): pieghe 2,3 s una volta
sola, poi rilette; margini 50 ms; «Fino ai margini» 40 ms; «Linea» 90-140 ms; «Cola» ferma ai margini 150-200 ms.

**Limiti.** Su Aurencast le famiglie del marmo sono molto spezzettate: i margini sono fitti e «Fino ai margini» prende
pezzi piccoli; lì serve prima unire le famiglie. La soglia delle pieghe del cantiere non vede le pieghe sulle maglie
fitte (specifica 007, punto 3).

**Prove.** `test/margini.test.ts` (5) e `prove/margini-finestra.cjs`.
