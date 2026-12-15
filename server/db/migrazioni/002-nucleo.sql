-- 002 · Il nucleo comune dei motori (specs/003-nucleo-motori).
-- Contenuto del mondo: le scelte della campagna per ogni motore (profilo scelto a ogni blocco della matrioska e ritocchi
-- voce per voce), i profili salvati con un nome, i ritocchi PERMANENTI di una scheda e il registro con Annulla.
-- Stato di gioco: i ritocchi VELOCI del tavolo, che scadono da soli e poi si torna alla programmazione.
CREATE TABLE mondo_regole (
  motore   TEXT PRIMARY KEY,
  scelte   TEXT NOT NULL,
  ritocchi TEXT NOT NULL
);
CREATE TABLE mondo_profili (
  codice      TEXT PRIMARY KEY,
  motore      TEXT NOT NULL,
  nome        TEXT NOT NULL,
  blocco      TEXT NOT NULL,
  valori      TEXT NOT NULL,
  descrizione TEXT NOT NULL,
  creato      TEXT NOT NULL
);
CREATE TABLE mondo_ritocchi (
  motore   TEXT NOT NULL,
  voce     TEXT NOT NULL REFERENCES mondo_entita(codice) ON DELETE CASCADE,
  percorso TEXT NOT NULL,
  valore   TEXT NOT NULL,
  motivo   TEXT NOT NULL,
  creato   TEXT NOT NULL,
  PRIMARY KEY (motore, voce, percorso)
);
CREATE TABLE gioco_ritocchi (
  codice   TEXT PRIMARY KEY,
  motore   TEXT NOT NULL,
  voce     TEXT NOT NULL,
  percorso TEXT NOT NULL,
  valore   TEXT NOT NULL,
  fine     TEXT NOT NULL,
  rif      TEXT NOT NULL,
  motivo   TEXT NOT NULL,
  creato   TEXT NOT NULL,
  tolto    INTEGER NOT NULL
);
CREATE INDEX gioco_ritocchi_motore ON gioco_ritocchi (motore, tolto);
CREATE TABLE mondo_registro (
  numero      INTEGER PRIMARY KEY AUTOINCREMENT,
  quando      TEXT NOT NULL,
  motore      TEXT NOT NULL,
  voce        TEXT NOT NULL,
  descrizione TEXT NOT NULL,
  righe       TEXT NOT NULL,
  annullata   TEXT
);
