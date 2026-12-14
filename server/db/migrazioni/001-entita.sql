-- 001 · Le entità del mondo (regole V1 e V9): codice fisso tipo-àncora, nome che si può cambiare,
-- posto nella matrioska dei luoghi (dentro = il codice del contenitore). Contenuto del mondo: prefisso mondo_.
CREATE TABLE mondo_entita (
  codice   TEXT PRIMARY KEY,
  tipo     TEXT NOT NULL,
  nome     TEXT NOT NULL,
  dentro   TEXT REFERENCES mondo_entita(codice),
  creata   TEXT NOT NULL,
  cambiata TEXT NOT NULL
);
