# Scheda: il tavolo dei modelli e i modelli studio

Richiesta di Nico (21/12/2026): il banco accetta i modelli studio e l'importazione di modelli, carica due modelli
distinti nella stessa finestra e apre più finestre insieme, come un browser.

## Come funziona

- **Tavolo** (`src/laboratorio/tavolo.ts`): ogni finestra ha il suo tavolo `TAV-nnnn`, in `<dati>/tavoli/TAV-nnnn.json`.
  Il tavolo ricorda la scultura aperta e i modelli `MOD-nnnn` messi accanto a lei, ognuno coi percorsi assoluti dei suoi
  file: il modello resta nella sua cartella, il banco non ne fa copie. Togliere un modello toglie solo il segno.
- **Un modello, più file**: i modelli a pezzi (es. destro, sinistro e fondo dello stesso corpo) si mettono sul tavolo
  come un modello solo e si muovono insieme.
- **Formati**: `.glb`, `.gltf` incorporato, `.obj`, `.stl`; al massimo 300 MB per modello. Un modello alto più di 20
  «metri» si legge in centimetri, più di 1000 in millimetri (lo dice l'elenco).
- **Fila**: i modelli visibili stanno a destra della scultura, coi piedi a terra e centrati in profondità, a 18 cm l'uno
  dall'altro; ◀ ▶ cambiano il posto. «Creta» li mostra del colore della scultura, per confrontare solo le forme.
  La scultura si può spegnere (per finestra). F inquadra tutto ciò che si vede, nella parte libera dagli strumenti.
- **Modelli studio**: cartelle scelte una volta (`<dati>/studio.json`, comuni a tutte le finestre); il banco mostra le
  sottocartelle fino a due livelli che hanno modelli dentro. Clic sul nome = tutta la cartella come un modello; «un file
  solo» = un file.
- **Finestre**: «Nuova finestra» o Ctrl+N apre un'altra finestra con un tavolo nuovo; all'avvio si riapre l'ultimo tavolo.
- **Dati**: `SCULTURA_DATI`, poi `dati` in `%APPDATA%\banco-scultura\impostazioni.json`, poi Documenti\Banco di scultura.

## Errori

BS-0010 modello illeggibile, troppo grande o di formato non aperto · BS-0011 modello o tavolo sconosciuto ·
BS-0012 cartella dei modelli studio sconosciuta.

## Limiti di oggi

I modelli sul tavolo si guardano e si confrontano: i pennelli lavorano solo sulla scultura. Scolpire un modello
importato (trasformarlo in argilla) è il pezzo dopo.
