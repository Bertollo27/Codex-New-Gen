# Codex New Gen

Il programma per creare e condurre campagne di gioco di ruolo, rifatto da zero il 13/12/2026.

- Regole per chi ci lavora: `CLAUDE.md`. Metodo (si plasma il front, la logica sta nel back): `docs/metodo.md`.
- Pezzi ripresi dal Codex di prima: `docs/pezzi.md`.

## Avvio
Serve Node 22.18 o più recente.

```
npm install
npm run build
npm start
```

Poi apri http://127.0.0.1:4500. I dati stanno nella cartella `dati` (o in quella indicata da `CODEX_DATI`); note e chat lasciate sui tasselli finiscono anche in `dati/note.jsonl`.

Per lavorare all'interfaccia con l'aggiornamento al volo: `npm run dev` e poi http://127.0.0.1:5500.
