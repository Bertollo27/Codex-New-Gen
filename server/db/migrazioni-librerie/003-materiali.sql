-- 003 · La libreria dei MATERIALI (Nico 15/12/2026, filiera approvata alle 21:05; specs/012-libreria-materiali).
-- Un materiale è una scheda (com'è, dove si usa, cosa non va insieme) più una ricetta procedurale: niente file di
-- partenza, quindi non passa dalla tabella «asset». Codici fissi: ms- la scheda, mv- il valore, unico in tutta la
-- libreria. Le combinazioni non si salvano: si calcolano dai valori.

CREATE TABLE materiali (
  codice TEXT PRIMARY KEY,               -- ms-0001
  nome TEXT NOT NULL UNIQUE,
  ricetta TEXT NOT NULL,                 -- la ricetta procedurale che lo dipinge
  origine TEXT NOT NULL,
  stile TEXT NOT NULL,                   -- JSON { mondo: [], resa: [] }
  misura TEXT NOT NULL,                  -- JSON { verso, venatura, ripetibile, note }
  dove TEXT NOT NULL,                    -- JSON: per campo, le parole dove si può usare
  esclusioni TEXT NOT NULL,              -- JSON [{ se, con, perche }]
  sa_fare TEXT NOT NULL,                 -- JSON: per asse, i valori con un rilievo suo che la ricetta sa già fare
  creato TEXT NOT NULL,
  cambiato TEXT NOT NULL
);

CREATE TABLE valori_materiale (
  codice TEXT PRIMARY KEY,               -- mv-0001, unico in tutta la libreria
  materiale TEXT NOT NULL REFERENCES materiali(codice) ON DELETE CASCADE,
  asse TEXT NOT NULL,
  ordine_asse INTEGER NOT NULL,
  ordine INTEGER NOT NULL,
  nome TEXT NOT NULL,
  base INTEGER NOT NULL,                 -- 1 = il valore di base dell'asse
  cambia TEXT NOT NULL,                  -- JSON: cosa cambia rispetto alla base
  dove TEXT NOT NULL,                    -- JSON: per campo, le parole dove si può usare
  esito TEXT,                            -- la revisione di Nico: approvato, rilievo suo, fuori; null = da rivedere
  nota TEXT NOT NULL DEFAULT '',
  deciso TEXT,
  UNIQUE (materiale, asse, nome)
);

-- Cosa hanno misurato i campioni cotti (il programma che li cuoce resta fuori dal core).
CREATE TABLE campioni_materiale (
  materiale TEXT NOT NULL REFERENCES materiali(codice) ON DELETE CASCADE,
  asse TEXT NOT NULL,                    -- '' per il campione della base
  valore TEXT NOT NULL,                  -- il nome del valore, 'base' per la base
  combinazione TEXT NOT NULL,
  file TEXT NOT NULL,
  rilievo REAL,
  colore REAL,
  cotto TEXT NOT NULL,
  PRIMARY KEY (materiale, asse, valore)
);

-- Le parole del «dove», comuni a tutta la libreria: ordine e condizione sono quelle degli assi della situazione.
CREATE TABLE parole_dove (
  campo TEXT NOT NULL,
  parola TEXT NOT NULL,
  PRIMARY KEY (campo, parola)
);
INSERT INTO parole_dove (campo, parola) VALUES
  ('tipo', 'muro'), ('tipo', 'pavimento'), ('tipo', 'tetto'), ('tipo', 'porta'), ('tipo', 'finestra'), ('tipo', 'scala'),
  ('tipo', 'tavolo'), ('tipo', 'sedia'), ('tipo', 'panca'), ('tipo', 'letto'), ('tipo', 'armadio'), ('tipo', 'scaffale'),
  ('tipo', 'cassa'), ('tipo', 'botte'), ('tipo', 'camino'), ('tipo', 'albero'), ('tipo', 'roccia'),
  ('materiale', 'pietra'), ('materiale', 'mattoni'), ('materiale', 'intonaco'), ('materiale', 'legno chiaro'),
  ('materiale', 'legno scuro'), ('materiale', 'paglia'), ('materiale', 'tegole'), ('materiale', 'ferro'),
  ('materiale', 'terra battuta'), ('materiale', 'erba'), ('materiale', 'acqua'), ('materiale', 'stoffa'), ('materiale', 'vetro'),
  ('tinta', 'nessuna'), ('tinta', 'rosso'), ('tinta', 'verde'), ('tinta', 'blu'), ('tinta', 'nero'), ('tinta', 'bianco'),
  ('ordine', 'curato'), ('ordine', 'in disordine'), ('ordine', 'vissuto'), ('ordine', 'devastato'),
  ('condizione', 'in rovina'), ('condizione', 'abbandonato'), ('condizione', 'integro'), ('condizione', 'trascurato'),
  ('condizione', 'bruciato'), ('condizione', 'in ricostruzione'),
  ('ceto', 'povero'), ('ceto', 'comune'), ('ceto', 'ricco'),
  ('ambiente', 'interno'), ('ambiente', 'esterno');
