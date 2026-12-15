-- 003 · Chi gioca nella campagna (specs/004-telefoni-al-tavolo): il legame profilo del giocatore → PG.
-- Stato di gioco: nasce da un invito del master o da lui a mano, e resta finché non lo toglie.
-- pg NULL = il giocatore è nella campagna ma il suo PG non c'è ancora.
CREATE TABLE gioco_partecipanti (
  profilo TEXT NOT NULL,
  pg TEXT REFERENCES mondo_entita(codice) ON DELETE CASCADE,
  creato TEXT NOT NULL
);
CREATE UNIQUE INDEX gioco_partecipanti_legame ON gioco_partecipanti(profilo, IFNULL(pg, ''));
CREATE UNIQUE INDEX gioco_partecipanti_pg ON gioco_partecipanti(pg) WHERE pg IS NOT NULL;
