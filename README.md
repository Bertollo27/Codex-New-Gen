# Codex New Gen

Il programma per creare e condurre campagne di gioco di ruolo, rifatto da zero il 13/12/2026.

- NG segue il metodo VibeRight. Istruzioni per chi ci lavora: `AGENTS.md`. Metodo (prima la pagina, poi il processo vero): `docs/metodo.md`.
- Pezzi ripresi dal Codex di prima: `docs/pezzi.md`.

## Avvio
Serve Node 22.18 o più recente.

```
npm install
npm run build
npm start
```

Poi apri http://127.0.0.1:4500. I dati stanno nella cartella `dati` (o in quella indicata da `CODEX_DATI`); note e chat con Claude sulle pagine stanno in `dati/banco/note.json`.

Per lavorare all'interfaccia con l'aggiornamento al volo: `npm run dev` e poi http://127.0.0.1:5500.
