# Scheda: ritocco dello scheletro

**Cosa fa.** Nico corregge i punti che le foto hanno messo male e fissa lo scheletro come ufficiale. Specifica 004.

**Come è fatto.**
- `src/scheletro/sezioni.ts` (funzioni pure): triangoli vicini, taglio con un piano, anelli, centro del volume, assi
  delle fette.
- `src/scheletro/partenza.ts` (puro, anche nella pagina): scheletro di partenza dalle foto coi ritocchi di prima.
- `src/scheletro/ritocco.ts`: controllo e salvataggio della voce `scheletro`, stato ufficiale.
- `src/pagina/scheletro.ts` (pannello) e `src/pagina/fette.ts` (tre fette con il regolatore di sensibilità): solo
  disegno e gesti, i conti stanno sopra.

**Misure (21/12/2026, container, scheda video software).** Orco di prova (23 mila triangoli): foto e scheletro 7,7 s;
«centro del volume» 25 ms; salvataggio 1 s dopo l'ultimo gesto; approvazione e ritorno a bozza visti nella catena;
riaprendo il modello i ritocchi restano.

**Limiti.** Le fette tagliano solo i triangoli entro 18 cm dal punto (cubo attorno). Su un modello senza figura umana
riconoscibile le foto mettono punti lontani (sull'orco: gomito dx a 71 cm): il ritocco li corregge, ma da 50 cm in su
serve «✋ Segna a mano» (pezzo 5).

**Prove.** `test/ritocco.test.ts` (7) e la prova nella finestra (a parte, `prove/`).
