-- 001 · L'anagrafe comune degli asset (specs/010-anagrafe-asset). Un solo file per tutte le librerie del programma
-- (dati/librerie.codex): gli asset non sono di una campagna. Codici fissi; cartella e nome vengono dal nome dell'export.

-- la scheda di variante: la cosa (es. «Assi di legno») e i suoi assi
CREATE TABLE schede (
  codice TEXT PRIMARY KEY,               -- sv-XXXX
  libreria TEXT NOT NULL,
  nome TEXT NOT NULL,
  cartella TEXT NOT NULL,                -- dal nome: superfici/assi-di-legno
  assi TEXT NOT NULL DEFAULT '[]',       -- JSON [{ nome, valori[] }]
  creata TEXT NOT NULL,
  UNIQUE (libreria, nome)
);

-- l'asset: dove sta, cosa vale sugli assi, i tag, il credito se viene da fuori, la revisione coi voti
CREATE TABLE asset (
  codice TEXT PRIMARY KEY,               -- prefisso della libreria + àncora (su-XXXX)
  libreria TEXT NOT NULL,
  scheda TEXT REFERENCES schede(codice),
  cartella TEXT NOT NULL,
  nome TEXT NOT NULL,
  estensione TEXT NOT NULL,
  valori TEXT NOT NULL DEFAULT '{}',     -- JSON { asse: valore }
  tag TEXT NOT NULL DEFAULT '[]',        -- JSON [tag]
  origine TEXT NOT NULL CHECK (origine IN ('nostro', 'esterno', 'vecchio')),
  fonte TEXT,                            -- da dove viene (id vecchio o della libreria esterna)
  credito TEXT,                          -- JSON del credito (B12), solo per gli esterni
  stato TEXT NOT NULL DEFAULT 'in revisione' CHECK (stato IN ('in revisione', 'pareggio', 'approvato', 'bocciato')),
  si INTEGER NOT NULL DEFAULT 0,
  no INTEGER NOT NULL DEFAULT 0,
  motivi TEXT NOT NULL DEFAULT '[]',     -- JSON dei motivi dei «no»
  creato TEXT NOT NULL,
  cambiato TEXT NOT NULL,
  UNIQUE (cartella, nome)
);

-- il censimento: ciò che è rimasto fuori e perché (serve a impostare il pacchetto base)
CREATE TABLE censimento (
  numero INTEGER PRIMARY KEY,
  libreria TEXT NOT NULL,
  scheda TEXT REFERENCES schede(codice),
  fonte TEXT NOT NULL,
  nome TEXT NOT NULL,
  motivo TEXT NOT NULL,
  quando TEXT NOT NULL,
  UNIQUE (libreria, fonte)
);
