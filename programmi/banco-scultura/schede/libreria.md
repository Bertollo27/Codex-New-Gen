# Scheda · Libreria dei modelli (0.5.0)

Richiesta di Nico del 21/12: tutti i modelli di studio stanno su D: in una libreria a cartelle per tipo di studio,
consultabile dal banco, con commenti (sul modello o su un punto), voti (generali o del punto) e «Archivia».

## Com'è fatta

- `<libreria>/originali/<tipo>/<modello>/`: i modelli nostri. Il banco li mostra in «Libreria · i nostri modelli».
- `<libreria>/studio/<tipo>/<modello>/`: i modelli esterni da analizzare (passano dal Banco di dissezione).
- Un modello è una cartella con i suoi file; le sottocartelle con modelli dentro sono modelli a sé (fino a 3 livelli).
- Se il dissettore ha diviso il modello in pezzi c'è `<nome>.livelli.glb` (un nodo per gruppo, una maglia per pezzo):
  il banco carica sempre quello al posto di `<nome>.glb`, e sul tavolo mostra i livelli da accendere e spegnere.
- Accanto ai file il banco tiene `_scheda.json` (commenti con voto e punto facoltativi, voto generale, archiviato) e
  `_anteprima.webp` (320 px, fatta la prima volta che il modello si apre, o con «Anteprime mancanti»).
- Dove: `SCULTURA_LIBRERIA`, poi `libreria` in `%APPDATA%\banco-scultura\impostazioni.json`, poi accanto alla
  cartella dei dati (sul pc2 `D:\NG-3D\libreria`).

## Nella finestra

- Elenco a schede per tipo (si aprono e si chiudono, lo stato si ricorda), filtro Da guardare / Archiviati / Tutti, ricerca.
- Passando col cursore: anteprima con voto e numero di commenti. Clic: il modello va sul tavolo e si apre la sua scheda.
- ⤓ archivia (sparisce dal banco e dal tavolo, i file restano), ↺ lo rimette fra quelli da guardare.
- Scheda: stelle del voto generale, commenti (📍 per guardare il punto), «📍 Su un punto» e poi clic sul modello,
  voto del commento, «Archivia».

## Errori

BS-0017 libreria non impostata, cartella fuori dalla libreria, scheda o anteprima non valida.

## Dopo

I tre ambienti del banco (Analizzare, Creare e modellare, Valutare e catalogare) e il quaderno delle regole: prima la demo.
