-- 002 · Le note di chi ascolta e valuta un asset (Nico 15/12/2026: «note legate al brano in generale o a un suo punto
-- specifico»). Valgono per ogni libreria: un commento all'asset intero, o a un punto (secondi dell'audio, o battuta).

CREATE TABLE commenti (
  numero INTEGER PRIMARY KEY AUTOINCREMENT,
  asset TEXT NOT NULL REFERENCES asset(codice) ON DELETE CASCADE,
  secondi REAL,                          -- il punto nell'audio, o null
  battuta INTEGER,                       -- il punto nella partitura, o null
  testo TEXT NOT NULL,
  autore TEXT NOT NULL,
  quando TEXT NOT NULL
);
CREATE INDEX commenti_asset ON commenti (asset);
