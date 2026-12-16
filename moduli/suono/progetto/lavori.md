# Lavori del cantiere «suono»

Chi sta facendo cosa e le decisioni di Nico, una per riga (CA6). Prima di iniziare, ogni thread legge `flusso.md`.

## Chi lavora

| Thread | Ramo | Passi |
|---|---|---|
| «Disegnare il flusso completo del cantiere suono» | `claude/project-thread-e9soks` | il flusso stesso (`flusso.md`, `lavori.md`, `modulo.json`) |
| «Progettare il gusto musicale del direttore d'orchestra» | (lavora fuori da NG, nei file del progetto) | F1, F7, F11, F12, F13, F18 (accordatore), F15, F26, F27 (compositore), F30, F31, F33 (direttore, modello) |
| «Progettare l'orchestra e l'editor del suono di NG» | `main` (librerie del core) | F2-F6, F8-F10, F14, F16, F17, F19-F25 |

Nessun thread ancora per F28, F29, F32, F34, F35 (regia del suono): vedi D1.

Le librerie (F2-F6, F8-F10, F14, F16, F17, F19-F25) stanno nel core: si cambiano solo con la procedura di `docs/core.md`.

## Decisioni di Nico

- 16/12/2026: il flusso del suono va bene «in linea di massima»; si ufficializza il cantiere «suono» col formato del regolamento.
- 16/12/2026: segni di «chi opera» (CA6): tondo ocra utente, rettangolo ocra bordato utente + Codex, rettangolo scuro Codex, esagono rosso mattone IA.
- 16/12/2026: misure da qualunque registrazione, suoni negli strumenti solo da fonti libere o rifatti da noi.
- 16/12/2026: si parte dagli strumenti di Iowa (uso libero, con credito); l'accordatore costruisce uno strumento alla volta.

## Decisioni in attesa

- **D1. Cantieri del suono.** Proposta: un solo cantiere «suono» con questo flusso; accordatore, compositore, direttore e
  regia diventano parti del cantiere curate da thread diversi, ognuno sui suoi passi. Alternativa: cinque cantieri
  separati (libreria nel core, accordatore, compositore, direttore, regia), come prevede oggi `docs/cantieri.md` per
  accordatore e compositore. Scegliere la prima cambia quella riga della guida.
- **D2. Dove stanno le capacità (F18).** Proposta: dentro lo strumento (file SFZ) con un indice a codici fissi accanto.
  Una libreria a parte raddoppierebbe le revisioni.
- **D3. Ordine di lavoro.** Proposta: accordatore (strumenti di Iowa e gli strumenti medievali che mancano), poi
  compositore, poi direttore, poi regia; il Tavolo per ultimo, ma i suoi requisiti valgono da subito.
- **D4. Effetti e brani clou.** Proposta: Correggi (F16) e le carte vere (F29) li prende chi cura la regia, senza un
  cantiere apposta.
- **D5. Prefisso del cantiere.** Proposta: `suono`, lo stesso delle azioni simulate dell'editor del suono
  (`client/src/simulazioni/suono.ts`), che a suo tempo entreranno qui. Va nell'elenco `condiviso/prefissi.json` (core)
  prima del primo codice del cantiere.
