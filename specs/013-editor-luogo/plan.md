# Piano: Editor del Luogo

- **Pagina** `client/src/luogo/EditorLuogo.tsx` (tela SVG, gesti, vista Master/Giocatori, strati, piani) e
  `PannelloLuogo.tsx` (i quattro blocchi, i dettagli della scelta, le richieste delle quest). La pagina tiene solo
  lo stato della vista (attrezzo, scelta, zoom, disegno in corso) e manda azioni `mappe.luogo.*`.
- **Simulazione** `client/src/simulazioni/luogo/`: `azioni.ts` (le azioni, con Annulla), `pianta.ts` (geometria,
  modelli, aggancio dei passaggi e delle porte al muro), `arredo.ts` (ricette e profili), `controlli.ts` (controllo
  della pianta e richieste delle quest), `pezzi-base.ts` (disegni in bianco e nero). I dati stanno nel banco sotto
  `luogo`.
- **Tipi** in `condiviso/tipi.ts` (`LuogoBM`, `ElementoLuogo`). Pagina `officina-luogo` con il tool `luogo`.
- **Costituzione**: le pagine non hanno logica, non tocca il core, i prefissi sono `mappe` (già nell'elenco), le icone
  vengono solo dalla legenda e le misure sono in metri.
- **Processo vero** (passo 7, dopo l'OK alla pagina): passa nel distretto Mappe col filtro `rifinisci`, riprendendo
  dal Codex di prima il compositore della resa e il controllo Storia ↔ mappa.
