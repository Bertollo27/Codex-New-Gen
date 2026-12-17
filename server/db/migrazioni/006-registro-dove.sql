-- Indietro e Annulla comuni (Nico 17/12/2026): ogni cambio del registro ricorda la schermata da cui è partito, così
-- Maiusc+⌫ annulla l'ultima azione e riporta lì; un Annulla ricorda quale riga ha annullato.
ALTER TABLE mondo_registro ADD COLUMN dove TEXT NOT NULL DEFAULT '';
ALTER TABLE mondo_registro ADD COLUMN annulla_di INTEGER;
-- gli Annulla scritti prima di questa migrazione: si riconoscono dalla descrizione
UPDATE mondo_registro SET annulla_di = 0 WHERE descrizione LIKE 'Annulla: %';
