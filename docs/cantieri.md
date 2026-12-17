# Lingua comune, distretti e cantieri di NG

> Quando leggerlo: prima di lavorare in un cantiere o in un distretto, o quando a un cantiere manca una parola.
> Le regole generali (livelli, porta, lingua comune, strada, salita di livello) sono quelle di VibeRight (skill
> `viberight`, `06-livelli`); qui ci sono solo i nomi e le scelte di NG. Decisioni di Nico del 16/12/2026
> (https://claude.ai/artifact/F7VVUUqpsTksq2iStnC4zG, regole CA1-CA10 del Doc «Regole NG»).

## Parole di NG
- **Cantiere** = modulo di VibeRight; **programma esterno** = un programma che NG lancia, col suo manifesto
  `SIS-`/`PRG-` (`docs/moduli.md`).
- Collaudo sul **pc2**, da una copia del ramo in una cartella a parte con la sua porta («Prova cantiere»).
- Le **Prove** su GitHub girano a ogni push sui rami `distretto/**` e `cantiere/**`, oltre che sulle PR e su `main` (Nico 17/12/2026): un ramo rotto o rimasto indietro si vede subito nella pagina Actions.

## I sei distretti

| Distretto | Cartella e ramo | Prefisso | Cantieri |
|---|---|---|---|
| Storia | `storia` | `storia` | `trama`, `quest`, `scena`, `scontri` |
| Schede | `schede` | `schede` | `schede-tipo`, `giocatori` |
| Mappe | `mappe` | `mappe` | `atlante`, `zona`, `luogo`, `tela` |
| Mondo 3D | `mondo-3d` | `mondo3d` | `materiali`, `oggetti`, `creature`, `cottura` |
| Suono | `suono` | `suono` | `accordatore`, `compositore`, `direttore`, `regia` |
| Mondo vivo | `mondo-vivo` | `vivo` | `effetti`, `recite` |

Accanto ai distretti c'è il **capannone dei motori** (Nico 17/12/2026): `moduli/capannone/` sul ramo
`distretto/capannone`, un ramo `cantiere/capannone-<motore>` per motore, prefisso `cap`. Lì nascono solo motori, subito
nel back e senza demo, e ne escono dopo i quattro cancelli del banco di prova (test, funzionamento, misura,
ottimizzazione); regole in `moduli/capannone/LEGGIMI.md`.

Cartella del distretto `moduli/<distretto>/` sul ramo `distretto/<distretto>`; cantiere in
`moduli/<distretto>/cantieri/<cantiere>/` sul ramo `cantiere/<distretto>-<cantiere>`. Importa asset, Revisione con i
voti, le librerie, profili e Annulla, Situazione e Mano del master restano nel core. Censimento da cui nascono:
https://claude.ai/artifact/G2iiey9a1m6VX32SuHC7fU.

## La lingua comune nel codice
- **Porta del core**: `server/porta.ts` (`chiama`, `annuncia`, `ascolta`, `nuovoCodice`) e i tipi di `condiviso/`.
  `test/cantieri.test.ts` lo controlla; le prese fatte prima della porta stanno in `test/porta-eccezioni.json` e si
  possono solo togliere. Porta del distretto: `moduli/<distretto>/porta.ts`, quando la prima parola serve a due cantieri.
- **Eventi**: `server/nucleo/eventi.ts` (`dichiaraEvento`, `ascolta`). Primo evento: `tempo.stagione.cambiata`
  (`{ chi, da, a, minuti }`, `chi` vuoto = il mondo).
- **Prefissi**: elenco unico `condiviso/prefissi.json`; un prefisso entra lì prima di essere usato.
- **Forme provvisorie** (regola CA11, Nico 17/12/2026): le forme dei dati di una pagina in prova stanno in
  `moduli/<distretto>/forme/` (solo tipi), e pagine e simulazioni le usano con `import type`. Entrano in `condiviso/`
  (core) una volta sola, rifinite, quando la pagina è approvata e il processo passa nel back: solo allora c'è la card
  del core. `test/forme.test.ts` blocca le forme di `condiviso/` che il back non usa (eccezioni di prima in
  `test/forme-condiviso.json`, solo in discesa) e il core che importa dalle forme dei distretti.
- Valgono anche nei cantieri: programmi esterni dal centralino col manifesto, cambi nel registro del nucleo con
  Annulla, regole iscritte al nucleo dei motori, parole di stato dalla scheda delle variabili, nessun gioco nel motore.

## Altri documenti dei cantieri
- `docs/cantieri-manifesto.md`: i campi di `modulo.json`.
- `docs/cantieri-progetto.md`: `flusso.md` con la legenda di chi opera, e `lavori.md`.
- `docs/cruscotto.md`: come i thread tengono aggiornato il cruscotto.

## Da dove si parte
- Fatte (PR 83, 16/12/2026): porta, eventi, elenco dei prefissi, prove dei moduli su GitHub.
- **Mondo 3D**: quello che c'è su `main` (`moduli/mondo-3d/`, fuori dal core) resta; il lavoro nuovo va su
  `distretto/mondo-3d` e il primo lavoro è la messa in regola (porta, Blender dal centralino, Annulla del nucleo,
  parole di stato, prefissi, prove su GitHub). Collegamento ancora da fare.
- **Suono**: al core chiedono la forma della partitura (DO11), un'azione `audio.misura` e gli eventi. Si collega prima
  l'accordatore, poi il compositore.
