-- 005 · Il motore del tempo (specs/007-motore-tempo). Stato di gioco: gli OROLOGI, in minuti dall'inizio dell'anno 1.
-- «mondo» è l'orologio della campagna; un PG ha una riga sua solo quando è in differita (gruppi a tempi sfalsati):
-- senza riga segue il mondo. Nessuna data unica per tutti.
CREATE TABLE gioco_orologi (
  chi    TEXT PRIMARY KEY,
  minuti INTEGER NOT NULL
);
INSERT INTO gioco_orologi (chi, minuti) VALUES ('mondo', 480);
