# Scheda · La porta di Claude (0.1.0)

Stesso schema della porta del banco di scultura. Claude scrive un comando in `<dati>/porta/entrata/<nome>.json`; il
banco, ogni secondo, li esegue uno alla volta in ordine di nome e scrive `<dati>/porta/uscita/<nome>.esito.json`
(`ok`, `valore` o `errore` + `codice`, `quando`). Il comando eseguito passa in `<dati>/porta/fatti/`.

| Comando | Cosa fa |
|---|---|
| `set.apri` `{nome, guarda, domanda, velocita?, elementi: [file \| {file, nome?, clip?, nota?}]}` | il modo normale di mostrare qualcosa a Nico: tavolo nuovo col cartellino, elementi con animazione e nota, scheda aperta davanti. Se un file manca non nasce nulla |
| ogni azione della pagina (`tavolo.*`, `libreria.*`) | stessi controlli della pagina; poi le schede si rileggono |
| `finestra.apri` `{tavolo?, nome?}` | apre (o porta davanti) la scheda del tavolo, o un tavolo nuovo |
| `finestra.foto` `{tavolo, vista?, tempo?, attesa?}` | inquadra dalla vista (`fronte`, `retro`, `lato`, `lato-destro`, `tre-quarti`, `alto`, `com-è`), ferma il tempo dove chiesto e salva `<nome>.png`: è la vista 3D disegnata dalla pagina (non lo schermo), così va anche con la finestra coperta |

```json
{ "comando": "set.apri", "dati": { "nome": "Camminata", "guarda": "Le ginocchia", "domanda": "Si piegano nel verso giusto?",
  "elementi": [ { "file": "D:\\NG-3D\\libreria\\originali\\corpi-e-anatomia\\base-0\\animabili\\reale_normale_uomo.glb", "clip": "camminata" } ] } }
```

Un file rotto o un comando sconosciuto non ferma la porta: diventa un esito con MV-0006.
