# Lavori del distretto Suono

Chi sta facendo cosa, le regole del campo e le decisioni di Nico, una per riga (CA6-CA8). Prima di iniziare, ogni
thread legge `flusso.md`, questo file e il progetto del suo cantiere (`cantieri/<cantiere>/progetto/`).

- Ramo del distretto: `distretto/suono` (riprende `main`; a `main` solo al collegamento, dopo il sì di Nico). Il vecchio
  ramo `cantiere/suono` non si usa più. I rami dei cantieri (`cantiere/suono-<cantiere>`) nascono da qui.
- Cantieri: `accordatore` (F1, F7, F11-F13, F18), `compositore` (F15, F26, F27), `direttore` (F30, F31, F33), `regia`
  (F28, F29, F32, F34, F35). Del core: F2-F6, F8-F10, F14, F16, F17, F19-F25.

## Regole del campo

Valgono per tutti i cantieri del distretto: tutta la musica ragiona in partitura (DO11), tranne la tastiera del
pianoforte; misure da qualunque registrazione, suoni solo da fonti libere o rifatti da noi; volumi tarati a monte, non al
Tavolo; parole interne col prefisso `suono`. Processi già comuni a due cantieri (salgono qui, CA9): la misura di un audio
contro un altro (accordatore e compositore) e la forma della capacità di uno strumento (accordatore e direttore).

## Chi lavora

| Thread | Ramo | Cantiere | Passi |
|---|---|---|---|
| «Disegnare il flusso completo del cantiere suono» | `claude/project-thread-e9soks` | distretto | il flusso stesso (`flusso.md`, `lavori.md`, `modulo.json`) |
| «Progettare il gusto musicale del direttore d'orchestra» | (lavora fuori da NG, nei file del progetto) | accordatore, compositore, direttore | F1, F7, F11, F12, F13, F18 (accordatore), F15, F26, F27 (compositore), F30, F31, F33 (direttore, modello) |
| «Progettare l'orchestra e l'editor del suono di NG» | `main` (librerie del core) | core | F2-F6, F8-F10, F14, F16, F17, F19-F25 |

Nessun thread ancora per il cantiere `regia` (F28, F29, F32, F34, F35).

Le librerie (F2-F6, F8-F10, F14, F16, F17, F19-F25) stanno nel core: si cambiano solo con la procedura di `docs/core.md`.

## Decisioni di Nico

- 16/12/2026: il flusso del suono va bene «in linea di massima»; si ufficializza il cantiere «suono» col formato del regolamento.
- 16/12/2026: segni di «chi opera» (CA6): tondo ocra utente, rettangolo ocra bordato utente + Codex, rettangolo scuro Codex, esagono rosso mattone IA.
- 16/12/2026: misure da qualunque registrazione, suoni negli strumenti solo da fonti libere o rifatti da noi.
- 16/12/2026: si parte dagli strumenti di Iowa (uso libero, con credito); l'accordatore costruisce uno strumento alla volta.
- 16/12/2026: tre livelli core > distretto > cantiere (CA7-CA9); Suono diventa distretto con quattro cantieri (accordatore, compositore e spartiti, direttore, regia). Chiude la D1.
- 17/12/2026: Nico conferma la proposta della D1: una filiera unica del suono, con accordatore, compositore, direttore e regia come cantieri dello stesso distretto curati da thread diversi.

## Decisioni in attesa

- **D2. Dove stanno le capacità (F18).** Proposta: dentro lo strumento (file SFZ) con un indice a codici fissi accanto.
  Una libreria a parte raddoppierebbe le revisioni.
- **D3. Ordine di lavoro.** Proposta: accordatore (strumenti di Iowa e gli strumenti medievali che mancano), poi
  compositore, poi direttore, poi regia; il Tavolo per ultimo, ma i suoi requisiti valgono da subito.
- **D4. Effetti e brani clou.** Proposta: Correggi (F16) e le carte vere (F29) li prende chi cura la regia, senza un
  cantiere apposta.
- **D5. Prefisso del distretto.** Proposta: `suono`, lo stesso delle azioni simulate dell'editor del suono
  (`client/src/simulazioni/suono.ts`), che a suo tempo entreranno qui. Va nell'elenco `condiviso/prefissi.json` (core)
  prima del primo codice del distretto.
