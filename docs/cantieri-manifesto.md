# Il manifesto `modulo.json`

> Quando leggerlo: quando nasce un cantiere o un distretto, o cambia cosa offre, usa o chiede.

| Campo | Contenuto |
|---|---|
| `nome` | nome della cartella |
| `distretto` | solo nel manifesto di un cantiere: il suo distretto |
| `prefisso` | il prefisso di tutte le sue azioni, i suoi eventi e i suoi dati (uno solo); in un cantiere è quello del suo distretto |
| `stato` | `idea`, `demo`, `approvato`, `sviluppo`, `collaudo` oppure `collegato` |
| `versione_lingua` | la versione della lingua del core che parla |
| `offre` | `{ azioni, eventi, codici, forme }`: le parole che mette a disposizione degli altri |
| `usa` | `{ azioni, eventi, moduli }`: le parole del core e degli altri moduli che usa |
| `chiede` | i bisogni in richiesta al core, detti come necessità (cosa serve e perché), non come parole già scelte |
| `programmi` | i codici dei programmi esterni che lancia (`SIS-0005`…) |
| `progetto` | la cartella del progetto, `progetto/` |
| `titolo` | facoltativo: il nome da mostrare nel cruscotto, se diverso dal nome della cartella |
| `adesso` | una riga su cosa si sta facendo ora nel cantiere (CA10) |
| `demo` | l'elenco delle demo vive (CA10): `{ titolo, link, stato, thread }`, con `stato` = `approvata` oppure `lavori` e `thread` = `{ titolo, id }` del thread che la cura; nel manifesto di un distretto può restare il link della pagina del suo flusso |
| `thread` | i thread che lavorano nel cantiere senza curare una demo: `{ titolo, id }` |
| `coordinatore` | solo nel manifesto di un distretto: il thread che lo coordina, `{ titolo, id }` |
| `collaudo` | esito e data del collaudo, `null` finché non c'è |
