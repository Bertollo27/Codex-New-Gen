# Scheda: motore dello scultore

| Voce | Valore |
|---|---|
| Cosa fa | Dalla ricetta e dai ritocchi al campo di distanza e alla superficie; i pennelli; «Trasforma in ricetta» |
| File | `src/motore/{campo,masse,pennelli,superficie,ricette,traduci,lavoratore}.ts` |
| Dati | nessuno sul disco: lavora in memoria (griglia del busto d'esempio: 169 × 85 × 155 nodi a 5 mm, ~9 MB per strato) |
| Messaggi del lavoratore | `carica`, `applica`, `inizia`, `anteprima`, `conferma`, `fantasma`, `traduci` |
| Errori | BS-0002 (griglia), più quelli del lavoratore riportati alla pagina come avviso |
| Prove | `test/motore.test.ts` (8) |
| Limiti noti | 5 mm sono grossi per volti e dita: sul pc2 si proverà a 2-3 mm; liscia, amalgama e stendi copiano il campo intero a ogni pennellata |
