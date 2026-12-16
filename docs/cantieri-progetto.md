# Il progetto di un cantiere: flusso e lavori (CA6, Nico 16/12/2026)

> Quando leggerlo: prima di lavorare in un cantiere (`progetto/flusso.md` e `lavori.md`).

Un cantiere nasce da un **diagramma di flusso** di quello che fa, che guida il lavoro comune dei thread che ci lavorano.
Sta nella cartella `moduli/<nome>/progetto/`:

- **`flusso.md`**: il diagramma in Mermaid (testo: si legge su GitHub e i thread lo aggiornano facilmente) e sotto
  l'elenco dei passi. Ogni passo ha un **codice fisso** (`F1`, `F2`…, mai riusato, anche se il passo si toglie), una
  riga su cosa fa, cosa riceve e cosa passa al successivo, **chi opera**, lo **stato** (da fare, in corso, fatto) e il
  thread che lo cura. Le PR del cantiere citano il passo su cui lavorano.
- **Chi opera** (Nico 16/12/2026) si vede nel diagramma da forma e colore; la forma basta anche senza colori. Le
  pagine interattive dei flussi usano gli stessi segni. La legenda fissa sta in cima a ogni `flusso.md`:

  | Chi opera | Quando | Segno |
  |---|---|---|
  | Utente | solo il master o il giocatore | forma tonda, ocra |
  | Utente + Codex | l'utente sceglie, il Codex propone o esegue | rettangolo ocra bordato di scuro |
  | Codex | automatico | rettangolo scuro |
  | IA | l'IA collegata | esagono rosso mattone |

  ```mermaid
  flowchart LR
    F1(["F1 · Il master carica un brano"]):::utente
    F2["F2 · Sceglie gli strumenti, il Codex propone"]:::insieme
    F3["F3 · Trascrizione in partitura"]:::codex
    F4{{"F4 · Proposta di arrangiamento"}}:::ia
    F1 --> F2 --> F3 --> F4
    classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
    classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
    classDef codex fill:#111,stroke:#111,color:#fff
    classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
  ```

  Le quattro righe `classDef` si copiano uguali in ogni flusso; ogni passo prende la forma e la classe del suo attore.
- **`lavori.md`**: chi sta facendo cosa (thread, ramo, passo) e le decisioni di Nico, con data, una per riga.
- Altri documenti, solo se servono davvero al lavoro comune (per esempio una tabella di misure), nella stessa cartella
  e nominati in `lavori.md`.

Regole:

- Il flusso si disegna in **ideazione** (tappa 1) e si approva con la demo (tappa 3): è parte dell'ok di Nico.
- `flusso.md` nel repository è l'originale. Le pagine interattive per Nico (come i flussi del 3D e del suono del
  16/12/2026) si ricavano da lì e non lo sostituiscono.
- Ogni thread che lavora nel cantiere legge `progetto/` prima di iniziare, segna in `flusso.md` il passo che prende e
  aggiorna flusso e lavori **nella stessa PR** che cambia il lavoro.
- Un passo nuovo, un passo tolto o un ordine diverso cambiano il flusso approvato: si chiedono a Nico prima.
