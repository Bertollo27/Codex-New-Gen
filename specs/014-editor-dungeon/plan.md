# Piano: sezione Dungeon

- Forme nella lingua comune: `condiviso/dungeon.ts` (core: card di Nico, riquadri «Approvazione del core» e «Passaporto»).
- Pagina senza logica: `client/src/dungeon/EditorDungeon.tsx` (mappa SVG, attrezzi, viste, livelli) e
  `PannelloDungeon.tsx` (Dungeon, Stanza, Quest, Livelli); si apre da `client/src/zona/EditorZone.tsx` («Dungeon ↓»).
- Simulazioni in `client/src/simulazioni/dungeon/`: `tabelle.ts` (funzioni, tipi, profili, voci, porte, quest
  d'esempio), `genera.ts` (generatore D30), `azioni.ts` (azioni `mappe.dungeon.*`, banco «dungeon», Annulla fino a 50).
- Prove in `test/mappe.test.ts` (fuori dal core, insieme a quelle dell'editor di zone).
- Una PR al core (forme + pagina + `core.json` che mette `test/mappe.test.ts` fuori dal core), poi una PR nel distretto
  Mappe con simulazioni, aggancio all'editor di zone e prove.
