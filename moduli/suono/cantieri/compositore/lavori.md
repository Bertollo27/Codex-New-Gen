# Lavori del cantiere Compositore e spartiti (distretto Suono)

Chi sta facendo cosa nel cantiere (CA6). Le decisioni di Nico e le regole del campo stanno nel registro del distretto, `../../../progetto/lavori.md`; qui solo quelle che riguardano questo cantiere.

- Ramo: `cantiere/suono-compositore`, nasce dal ramo `distretto/suono` quando il primo thread ci lavora e vi torna da solo quando le prove passano.

## Chi lavora

| Thread | Passi | Adesso |
|---|---|---|
| Progettare il gusto musicale del direttore d'orchestra | F15, F26, F27 | F27: `compositore.ts` (clima → mood → sezione con tutti gli strati e la loro soglia) e `do11.ts` (partitura MusicXML + foglio del direttore); prove in `moduli/suono/test/compositore.test.ts`. Base: l'improvvisatore della PR 159. Ciclo misura-correggi da validare con Nico |
| Suonare dal vivo la libreria musicale | F27 (improvvisatore dal vivo, `improvvisatore/`) e cantiere Direttore | compositore del 13/12 portato in TypeScript (PR 159); legge `new Compositore(cap).sezione(clima)` → `{ battute, strati }` e applica la tensione filtrando gli strati per soglia |

## Riguarda questo cantiere

- Regola di Nico (16/12): il compositore si sviluppa sul suo ramo e si unisce solo quando Nico dice che è pronto.
- Accordo coi thread (17/12): il compositore SCRIVE la musica (tutti gli strati, ognuno con la soglia di tensione); il direttore sceglie quando chiedere la sezione dopo e la suona. Le note sono `NotaScritta` (strumento della libreria, midi, t e d in secondi dall'inizio battuta, vel, articolazione, strato).
