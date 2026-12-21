# Scheda: la porta di Claude e il cassetto degli script

Richiesta di Nico (21/12/2026): il banco deve permettere a Claude un lavoro diretto, con dentro gli script che gli
servono per lavorare in futuro col minimo sforzo.

## La porta

Claude scrive un comando in `<dati>/porta/entrata/<nome>.json`; il banco, ogni secondo, li esegue uno alla volta in
ordine di nome e scrive `<dati>/porta/uscita/<nome>.esito.json` (`ok`, `valore` o `errore` + `codice`, `quando`). Il
comando eseguito passa in `<dati>/porta/fatti/`: è il diario del lavoro diretto, non si cancella.

```json
{ "comando": "tavolo.metti", "dati": { "tavolo": "TAV-0001", "file": ["D:\\NG-3D\\prove\\x\\x.glb"], "nome": "Prova" } }
```

| Comando | Cosa fa |
|---|---|
| ogni azione della pagina (`scultura.*`, `tavolo.*`, `studio.*`) | stessi controlli della pagina; poi tutte le schede si rileggono |
| `finestra.apri` `{tavolo?, nome?}` | apre quel tavolo in una scheda e la porta davanti (o un tavolo nuovo); `nome` dà il nome alla scheda. Per mostrare a Nico dei set da guardare: un tavolo per set, col nome del set |
| `finestra.foto` `{tavolo?, vista?, attesa?}` (senza tavolo: la scheda davanti) | gira la vista (`fronte`, `retro`, `lato`, `lato-destro`, `tre-quarti`, `alto`, `com-è`), inquadra tutto e salva `<nome>.png` accanto all'esito |
| `script.elenco` | gli script del cassetto |
| `script.lancia` `{nome, argomenti, tavolo?, nomeModello?}` | lancia uno script; se riesce e produce modelli e c'è `tavolo`, li mette sul tavolo |

Un file rotto o un comando sconosciuto non ferma la porta: diventa un esito con BS-0013.

## Il cassetto degli script

`script/script.json` (viaggia col banco) e `<dati>/script/script.json` (aggiunti dopo, e a parità di nome vincono)
elencano gli script: nome, descrizione, motore (`python` o `blender`), file, argomenti per nome. Il banco lancia solo
questi, mai comandi liberi. Ogni lancio ha la sua cartella `<dati>/lavori/LAV-nnnn/` (anche nella variabile
`BANCO_LAVORO`), con `lancio.json` e `uscita.txt`; nei valori degli argomenti `{lavoro}` diventa quella cartella.
Gli script Blender partono da `avvio_blender.py`, che lascia loro solo i propri argomenti.

I programmi si indicano in `%APPDATA%\banco-scultura\impostazioni.json`: `"python"` e `"blender"`, percorsi assoluti
(sul pc2 il Blender NG in `D:\NG-3D\programmi\blender`). Manca il programma: BS-0015.

Script di oggi (dal lavoro sui modelli anatomici del 21/12): `carica`, `unisci`, `esporta-anatomico`, `viste`,
`profili`. `anatomia` entra quando è stabile.

## Errori

BS-0013 comando della porta · BS-0014 script sconosciuto o descritto male · BS-0015 programma mancante.
