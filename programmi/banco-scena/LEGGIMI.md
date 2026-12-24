# Banco della scena (PRG-0014)

Programma a sé per Windows sulla base comune dei banchi (`../comune`). Mostra una **scena generata dal motore dei
modelli** (la catena di regole della libreria, `programmi/motore-modelli`) e la fa cambiare dal vivo.

**Richiesta** (Nico 24/12/2026 18:40): «proviamo prima un attimo il nuovo schema, obiettivo avere la scena dell'angolo,
il cursore del lusso per modificarne il livello e un pulsante per fare una rigenerazione del seed, il tutto apribile
nel banco della scena che crei sulla base degli altri banchi». Dal Banco di Dissezione vale il suo giudizio: «volevo
meno cose a schermo e più chiarezza grafica». Quindi: scena a tutto schermo, sotto solo i cursori e «🎲 Nuovo seme».

## Cosa fa

- Una scheda per scena (schede stile browser della base comune); la prima è l'**Angolo di stanza**.
- I **cursori** vengono dal motore (`regole/pannello.json`): oggi il lusso (0 povera … 1 lussuosa), gli altri chiusi
  sotto «Altro». Il banco non sa quali cursori esistono: quando il motore ne aggiunge uno, il banco lo mostra da sé.
  Senza pannello mostra solo il lusso.
- Il cursore genera quando lo si lascia; «🎲 Nuovo seme» (o il tasto R) rigenera con un altro seme.
- Mentre il motore lavora resta la scena di prima: ogni pezzo nuovo prende il posto del suo appena arriva (prima la
  stanza, poi tavolo e sedie). Un cambio a metà ferma la generazione vecchia (con tutti i suoi processi figli) e la nuova parte solo quando la vecchia è chiusa davvero: mai due Blender insieme. Il programma scrive `<dati>/registro.log`: avvio, chiusura, cadute della pagina o della GPU, errori, motori lanciati e fermati. Il motore gira sempre in modalità banco (`MOTORE_BANCO=1`: un glb per pezzo, niente .blend né montaggio finale) con la sua cache in `<dati>/cache-motore`, così un cambio di lusso non rifà i muri. All'apertura di una scheda, se la sua scena non è ancora fatta, compare subito la più recente già fatta (alla primissima apertura quella allegata al programma, `scena-di-partenza/`, glb compressi con meshopt) e i pezzi veri prendono il suo posto man mano. In basso: il pezzo in costruzione (se il motore manda `{"evento":"passo","nome"}`), i pezzi già pronti e i secondi passati. Se il pannello del motore ha delle «scelte» (composizione delle sedute, posti, forma del piano) compaiono come menu; «automatico» non va nella ricetta. Gli avvisi del motore (es. mobili compenetrati) restano in giallo finché non si clicca o si rigenera. Ogni combinazione di seme, lusso, cursori e scelte ha la sua cartella, così tornare a una già vista non rigenera. Se il motore si ferma, un avviso fisso dice dove e perché (registro intero in `errore.txt` nella cartella della generazione) e torna intera la scena di prima.
- Ogni scena fatta resta su disco (`<dati>/scene/<ricetta>/seme-N/lusso-LLLL/`): tornare a un lusso già visto è
  immediato. Con un lusso nuovo il motore rifà tutto (la stanza costa ~5 s e le sedie si mettono secondo le misure del
  tavolo, che cambiano col lusso); i pezzi arrivano man mano, le sedie in parallelo (l'ordine è il campo `n`).
- Camera: trascina per girare, barra dello zoom a destra con la rotella, WASD per spostarsi (base comune).

## Punto di contatto col motore (concordato col thread della libreria di regole, 24/12)

| | |
|---|---|
| Chiamata | `<python> catena.py RICETTA CARTELLA` dalla cartella del codice del motore; RICETTA = `{"id":"angolo","seme":N,"lusso":0..1,"cursori":{…}}` |
| Risposta | su stdout una riga per evento: `{"evento":"pezzo","glb":"<assoluto>","nome":"sedia","n":3}` (glb già montato in coordinate della scena, colori ai vertici) e alla fine `{"evento":"fine","json":"<assoluto>"}`; le altre righe si scartano |
| Pannello | `<motore>/../regole/pannello.json` = `{ "cursori": [ { id, titolo, min, max, passo, predefinito, descrizione?, gruppo?, etichette? } ] }` |
| Codice del motore | resta in un posto solo (il thread della libreria): il banco lo chiama e basta |

## Dove stanno le cose sul PC

`%APPDATA%\banco-scena\impostazioni.json` = `{ "python": "…\\python.exe", "motore": "…\\programmi\\motore-modelli\\codice", "dati": "…" }`.
Senza impostazioni: `python` del sistema e il motore nella copia del repository di `aggiornamento.json`. Dati di partenza in
`Documenti\Banco della scena`. Il motore vuole **Python 3.13 col modulo bpy 5.x** (Blender come libreria, niente Blender
installato) più numpy e scipy: lo prepara `strumenti/prepara-motore.ps1 -Repo <repository>` (una volta per PC, ~450 MB).

## Tempi (container a 4 core, 24/12)

Col motore in prova (PR 352): angolo intero 35-90 s secondo il lusso (il trono è il pezzo più pesante), stanza ~5 s.
Sul PC dipende dal processore. Le foto Cycles della libreria non servono al banco: il banco disegna i glb da sé.

## Prove

`npm test` (regia, motore, pannello con un motore finto in Node), `npm run typecheck`. Nella finestra vera:
`xvfb-run node prove/finestra.cjs <dati> [python] [motore]` (scena, lusso al massimo, nuovo seme; foto accanto ai dati).
