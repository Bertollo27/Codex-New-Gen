# Piano: sezione Dungeon

- Tutto in prova, fuori dal core (Nico 17/12 05:19: «non è matura per il core, resta in revisione e sviluppo»; PR 137
  chiusa). Le forme stanno in `client/src/dungeon/forme.ts` (pagina); le simulazioni hanno le loro parole in
  `tabelle.ts`. Passano in `condiviso/` solo quando Nico le giudica mature, con la sua card.
- Pagina senza logica: `client/src/dungeon/EditorDungeon.tsx` (mappa SVG, attrezzi, viste, livelli) e
  `PannelloDungeon.tsx` (Dungeon, Stanza, Quest, Livelli); si apre da `client/src/zona/EditorZone.tsx` («Dungeon ↓»).
- Simulazioni in `client/src/simulazioni/dungeon/`: `tabelle.ts` (funzioni, tipi, profili, voci, porte, quest
  d'esempio), `genera.ts` (generatore D30), `azioni.ts` (azioni `mappe.dungeon.*`, banco «dungeon», Annulla fino a 50).
- Prove in `test/simulazioni.test.ts` (fuori dal core).
