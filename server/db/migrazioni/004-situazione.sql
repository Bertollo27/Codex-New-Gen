-- 004 · La scheda delle variabili (specs/006-scheda-variabili, regole V3-V4).
-- Contenuto del mondo: il VOCABOLARIO della campagna (assi e parole, parole figlie con la madre, parola di base) e la
-- SITUAZIONE scritta su un'entità (per asse una parola e, se serve, un'intensità 0-100), che vale anche per tutto ciò
-- che l'entità contiene. Stato di gioco: le FORZATURE veloci del tavolo, che scadono come i ritocchi veloci del nucleo.
CREATE TABLE mondo_assi (
  nome   TEXT PRIMARY KEY,
  parole TEXT NOT NULL,
  madri  TEXT NOT NULL,
  base   TEXT,
  fonte  TEXT,
  ordine INTEGER NOT NULL
);
CREATE TABLE mondo_situazione (
  entita    TEXT NOT NULL REFERENCES mondo_entita(codice) ON DELETE CASCADE,
  asse      TEXT NOT NULL,
  parola    TEXT NOT NULL,
  intensita INTEGER,
  PRIMARY KEY (entita, asse)
);
CREATE TABLE gioco_forzature (
  codice    TEXT PRIMARY KEY,
  entita    TEXT NOT NULL REFERENCES mondo_entita(codice) ON DELETE CASCADE,
  asse      TEXT NOT NULL,
  parola    TEXT NOT NULL,
  intensita INTEGER,
  fine      TEXT NOT NULL,
  rif       TEXT NOT NULL,
  motivo    TEXT NOT NULL,
  creato    TEXT NOT NULL,
  tolto     INTEGER NOT NULL
);
CREATE INDEX gioco_forzature_attive ON gioco_forzature (tolto);
-- Il vocabolario di partenza: gli assi della Situazione del Codex di prima. Stagione e ora le darà il motore del tempo.
INSERT INTO mondo_assi (nome, parole, madri, base, fonte, ordine) VALUES
  ('stagione', '["primavera","estate","autunno","inverno"]', '{}', NULL, 'tempo', 1),
  ('ora', '["alba","mattina","pomeriggio","tramonto","notte"]', '{}', 'mattina', 'tempo', 2),
  ('meteo', '["sereno","pioggia","temporale","neve","bufera","nebbia","vento"]', '{"temporale":"pioggia","bufera":"neve"}', 'sereno', NULL, 3),
  ('ordine', '["curato","vissuto","in disordine","devastato"]', '{}', 'vissuto', NULL, 4),
  ('condizione', '["integro","trascurato","abbandonato","in rovina","bruciato","in ricostruzione"]', '{"in rovina":"abbandonato"}', 'integro', NULL, 5),
  ('folla', '["vuota","poca","normale","affollata"]', '{}', 'normale', NULL, 6),
  ('evento', '["normale","festa","mercato","lutto","allarme","assedio"]', '{}', 'normale', NULL, 7),
  ('controllo', '["nessuno"]', '{}', 'nessuno', NULL, 8);
