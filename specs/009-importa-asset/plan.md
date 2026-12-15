# Piano: Importa asset

- Tipi in `condiviso/tipi.ts` (Importo, SchedaVariante, Candidato, RigaPasso…), tool `superfici` sulla pagina Officina › Editor › Superfici.
- Simulazione `client/src/simulazioni/importa.ts` (azioni `importa.leggi|apri|passo|modifica|decidi|asse|chiudi`), dati vecchi
  in `simulazioni/superfici/` (inventario ridotto + miniature 160 px delle 22 assi a colori).
- Pagina `client/src/importa/ImportaAsset.tsx`, aperta da ogni editor con la sua `libreria`.
- Nel back va un passo alla volta, quando Nico lo fissa: prima i passi 1 e 4 (senza IA), poi l'analisi delle superfici, poi i tag.
