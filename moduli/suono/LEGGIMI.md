# Distretto «suono»

La filiera completa del suono di NG: fonti, verifiche, accordatore, catalogo, librerie, compositore, direttore
d'orchestra, regia degli effetti e uso al Tavolo. Nato il 16/12/2026 come cantiere, lo stesso giorno diventato distretto
(CA7-CA9) con quattro cantieri in `cantieri/`: `accordatore`, `compositore`, `direttore`, `regia`. Per ora è in stato
`idea`: niente codice finché Nico non approva il flusso e le decisioni in attesa.

- Flusso comune e passi del core: `progetto/flusso.md`; passi di ogni cantiere: `cantieri/<cantiere>/progetto/flusso.md`.
- Chi lavora, regole del campo e decisioni: `progetto/lavori.md`.
- Regole di distretti e cantieri: `docs/cantieri.md`.

## Musica dal vivo (dal 17/12/2026)

Primo codice del distretto, in un modulo con server e pagina propri come il Mondo 3D (fuori dal core).
- **Esecutore** (`cantieri/direttore/esecutore/`): suona gli strumenti SFZ della libreria con le regole della resa.
- **Improvvisatore** (`cantieri/compositore/improvvisatore/`): scrive le battute dal mood scelto, riprendendo il
  compositore della demo del 13/12 (brani originali a strati, `brani.json`).
- **Server** (`server/`, porta **4520**): azioni `suono.vivo.*`, la libreria in `/libreria/<strumento>/…`.
- **Pagina** (`client/`): mood, tensione, Suona/Ferma, il perché di ogni scelta.
- Libreria: cartella in `SUONO_LIBRERIA`, altrimenti `<dati>/suono/libreria-sfz/<strumento>/` (sfz, json, campioni/).
- Comandi: `npm run build:suono`, `npm run start:suono` (anche da «Avvia Codex New Gen.bat»), `npm run test:suono`;
  pagina su http://127.0.0.1:4520
