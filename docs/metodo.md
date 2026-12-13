# Metodo: si plasma il front, si lega il back

Deciso da Nico il 13/12/2026.

## Modo Plasma
- Interruttore visibile solo al proprietario. Acceso: ogni tassello si trascina, si ridimensiona, si aggiunge da una tavolozza, si toglie.
- La disposizione è un DATO (schermata → tasselli con posto, misura, tipo, azione), salvato dal server con versioni e Annulla. Il codice del front sa solo disegnare i tipi di tassello.

## Note e chat sui tasselli
- Su ogni tassello: una nota o una chat con Claude. Ogni messaggio porta schermata, tassello, posizione e (se vuoi) una foto.

## Catalogo delle azioni
- Ogni azione del server ha un nome (`luogo.crea`), cosa riceve, cosa restituisce, chi può usarla.
- Un bottone porta solo il nome dell'azione. Azione mancante = tassello «da collegare»: premuto, manda la richiesta a Claude.

## Com'è fatto adesso (13/12/2026)
- Server: `server/avvio.ts` (porta 4500), una sola porta per le azioni `POST /api/azione {nome, dati}` e il catalogo `GET /api/catalogo`.
- Catalogo: `server/azioni/catalogo.ts` (`registraAzione`). Prime azioni: `plasma.leggi|salva|annulla`, `nota.lascia|elenco|fatta`.
- Database: `server/db/database.ts`, migrazioni numerate (1 disposizioni, 2 note).
- Interfaccia: `client/src/App.tsx` (cornice, Plasma, ispettore con note e chat); parla col server solo da `client/src/server.ts`.
- Navigazione: il sigillo di ceralacca in alto a sinistra (`client/src/Sigillo.tsx`) è l'interfaccia unica fra le schermate. Al centro il bottone delle impostazioni (pannello ancora vuoto). Aperto, lo stesso cerchio si ingrandisce: ogni giro è una fascia attorno al sigillo divisa in sezioni (primo giro Storia / Officina / Tavolo); le chiuse mostrano solo il simbolo, l'aperta prende più spazio e scrive il nome; il giro dopo compare solo se l'aperta ha un sottogruppo. Albero e forma delle raggiere sono un dato del server (`server/azioni/navigazione.ts`, azioni `navigazione.leggi|salva|annulla`, migrazione 3), con versioni e Annulla; le azioni accettano solo schermate dell'albero. Compatto fino a 5 giri (fasce che si assottigliano). In Plasma il cerchio resta aperto, mostra i 5 giri previsti e si plasma dal pannello «Raggiere»: nome, simbolo, ordine, voci accanto e sottovoci, grandezza e posizione del sigillo (anche col centro fuori schermo: si trascina, il ⚙ si centra nella cera visibile e le fasce si stringono all'angolo della finestra), spessore di ogni giro, spazio della sezione aperta, arco e stacco. Storia, Officina e Tavolo non si tolgono. Col mouse il sigillo si apre entrando nella sua «area di apertura» (raggio plasmabile, cerchio tratteggiato in Plasma), la sezione sotto il cursore si allarga e apre il suo giro, uscendo dal bordo esterno si passa ai figli; fuori da area e ventaglio si richiude. Sul telefono si usa a tocchi.
- Storia: l'ambiente dove nasce la trama, dal breve al generico. C'è nel sigillo ma è vuoto: da portare in road map.
- Note e chat: nel database e in `dati/note.jsonl`, che Claude legge dal PC. Le risposte di Claude entrano con `nota.lascia` e `da: "claude"`. Prossimo passo: farle viaggiare dalla casella online, così arrivano anche col PC lontano.
- Prove: `test/front-senza-logica.test.ts` (il front non importa il server, da condiviso/ solo tipi, niente fetch fuori da server.ts), `test/plasma.test.ts`.

## Ordine
1. Cornice con Plasma, note e chat.
2. Nico plasma Officina e Tavolo con tasselli segnaposto.
3. Tassello per tassello si decide l'azione; il pezzo giusto del Codex di prima entra nel back, ripulito.

## Francobolli (Nico 13/12/2026)

In Plasma, «✉ Francobolli» apre l'album degli editor e delle pagine già fatti per il Codex di prima, divisi per area. Ogni francobollo ha un'anteprima della demo vera. Nico lo piazza dove vuole quella funzione e ci scrive sopra, nelle note, cosa pensava di farci: così si decide come riprendere ogni pezzo. Fuori da Plasma un francobollo apre la sua demo. L'elenco sta in `server/francobolli/elenco.json` (azioni `francobollo.elenco` e `francobollo.leggi`), le foto in `client/public/francobolli/<id>.webp`. Un francobollo senza foto mostra «senza anteprima».
