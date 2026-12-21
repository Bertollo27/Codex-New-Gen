# Ricette a solidi (manifold-3d)

Regola di Nico (21/12): manifold è uno strumento del banco, da usare ogni volta che serve e conviene. Solidi netti e
booleani (armi, armature, oggetti, fori, spigoli) con manifold; scultura morbida dei corpi con la griglia del motore.

## Formato «solidi/1»
`{ formato: "solidi/1", nome, pezzi: [{ nome, forma: Nodo }] }`, misure in metri, y in alto.
Nodo: `cubo [x,y,z]` · `cilindro {h, r, r2?, lati?}` (asse y) · `sfera {r, lati?}` · `estrusione {profilo, h, cima?, torsione?, passi?}`
· `tornio {profilo, gradi?, lati?}` · `unisci | togli | interseca | scafo [Nodo…]`; su ogni nodo `sposta`, `ruota` (gradi), `scala`.
Limiti: 100 m, 2000 nodi, 256 lati. I profili si girano da soli in senso antiorario (manifold vuole così). Errore BS-0018.

## Dove va
Azioni `solidi.prova` (solo misure) e `solidi.crea` (libreria `originali/<tipo>/<nome>/`: `<nome>.glb` una maglia per
pezzo con `_PEZZO` ed `extras.pezzi`, `<nome>.solidi.json`, `misure.json`; con `tavolo` lo mette anche sul tavolo).
Nella pagina: riquadro «Solidi» sopra la libreria. Esempio: `esempi/spada.solidi.json`.
