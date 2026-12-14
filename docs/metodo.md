# Metodo: prima la pagina, poi il processo vero

Deciso da Nico il 13/12/2026 (la prima versione, «tutto nel back da subito», è nel ramo `archivio/back-13-12`).

## Le tre parti
1. **Pagine** (`client/src/`, fuori da `simulazioni/`): disegnano e mandano azioni per nome, niente altro. Parlano col programma solo da `client/src/server.ts`.
2. **Simulazioni** (`client/src/simulazioni/`): i processi PROVVISORI che fanno funzionare le pagine mentre Nico le prova. Ogni simulazione risponde a un'azione con lo stesso nome e la stessa forma che avrà quella vera. Salvano i loro dati nel banco del server (`dati/banco/<chiave>.json`).
3. **Back** (`server/azioni/`): i processi DEFINITIVI, e solo quelli approvati. Per ora è vuoto.

`client/src/server.ts` decide chi risponde: se l'azione è nel catalogo del back va al server, se no alla sua simulazione. La pagina non lo sa.

## Il giro di una pagina
1. Nico plasma la pagina (tasselli, bottoni, francobolli) e scrive le note su cosa vuole.
2. Claude la fa funzionare con le simulazioni, finché Nico la approva.
3. Approvata: il processo si riscrive nel back riprendendo i pezzi del Codex di prima (`docs/pezzi.md`), con le sue prove. La simulazione di quell'azione e la sua prova si cancellano nella stessa PR. La pagina non si tocca.

Niente righe superflue: niente lavori a metà né codice «per dopo». Quello che si toglie resta nella storia di git.

## Penpot, demo e codice (Nico 14/12/2026)
- **Penpot = scheletro.** Lì si mette solo ciò che viene facile: riquadri, disposizione, testi, colori base. Quello che è difficile da disegnare (comportamenti, raggiere, editor) è una forma semplice nel posto giusto con una nota breve che rimanda alla bolla della mappa glifo. Niente disegni elaborati, niente ragionamenti lunghi, niente immagini.
- **Demo = pagine per capire.** Quando serve far vedere un'idea, Claude fa una pagina (artifact) da mostrare a Nico. Le demo non entrano in Penpot né nel repository.
- **Codice solo dopo l'ok.** Una pagina entra nel programma (front + simulazioni, poi back) solo quando Nico l'ha approvata.

## Modo Plasma, note e chat
- Interruttore ✎ Plasma. Acceso: ogni tassello si trascina, si ridimensiona, si aggiunge da una tavolozza, si toglie, si lega a un'azione (vera o «simulata»). Senza azione è «da collegare»: premuto, manda la richiesta a Claude.
- La disposizione è un dato (schermata → tasselli), con versioni e Annulla.
- Su ogni tassello note e chat con Claude, salvate in `dati/banco/note.json`, che Claude legge dal PC.

## Com'è fatto adesso (13/12/2026)
- Server: `server/avvio.ts` (porta 4500). `POST /api/azione` e `GET /api/catalogo` per le azioni vere (nessuna per ora), `/api/banco/<chiave>` per i dati delle simulazioni, e la pagina costruita.
- Simulazioni attive: `navigazione.*` (sigillo), `plasma.*` e `nota.*` (Plasma e note), `francobollo.*` (album), `pagina.leggi` (cosa contiene ogni pagina), `campagna.*` (ingresso), `bolle.*` e `fuoco.*` (tool a bolle), `bacheca.*` (Bacheca), `preparazione.*` (Bacheca di Officina). Elenco in `client/src/simulazioni/indice.ts`.
- Ingresso «Le mie campagne» (`client/src/Ingresso.tsx`): campagne come master e come giocatore; per ora solo la Campagna di prova. Si torna qui dalle impostazioni (⚙ del sigillo).
- Tool a bolle (14/12/2026, demo approvata da Nico): Tavolo › Mappa e Tavolo › Glifo mostrano le stesse bolle con gli stessi petali; il fuoco è uno solo (`fuoco.*`) e Tab passa dall'una all'altra tenendolo. La scena (`client/src/bolle/scena.ts`) disegna e fa muovere; mondo, ricetta dei petali e stato delle voci sono nella simulazione `bolle.*`. Il mondo è neutro, generato nella simulazione (niente esempi né asset dal Codex di prima, Nico 14/12/2026).
- Bacheca del Tavolo (14/12/2026, demo approvata da Nico): segue il fuoco e tiene pronta la sua scheda senza aprirla; la scheda intera si apre sopra (doppio clic su bolla, petalo o voce in Mappa e Glifo) con tutte le foglie, anche quelle che adesso non sono petali. Registro a fasce Tenute · Adesso · Di recente · Dormienti (a mazzetti) · Uscite, riordinato da una regola unica con profili di pulizia; non si riordina mentre la guardi e ogni mossa automatica si annulla. Tab: Mappa → Glifo → Bacheca → Mappa. Tempo e scena sono di prova (⏩, Cambia scena, Fine sessione) finché non arrivano i motori veri.
- Bacheca di Officina = preparazione (14/12/2026, demo approvata da Nico): la scaletta della prossima sessione in quattro gruppi (Apertura: dove sono i PG e chi c'è; Probabili: le quest accese, i loro legati e le tappe; In arrivo: gli eventi del calendario, vuoto finché non c'è il motore del tempo; Di riserva: le aggiunte del master). Ogni carta mostra le sezioni ancora vuote («manca»): toccandole la scheda si apre lì. In Officina la scheda non entra nel registro e la pulizia è ferma. «▶ Porta al tavolo» precarica la Bacheca del Tavolo (Probabili tenute, Apertura in Adesso), annullabile.
- Albero delle pagine (14/12/2026): lo stesso dello scheletro su Penpot e della mappa di progetto, con id fissi (`officina-atlante`, `tavolo-glifo`…). Ogni pagina non ancora progettata mostra la sua strada, «Da progettare», una riga su cosa sarà e il nodo della mappa di progetto (📎). L'aspetto (Storia, Officina, Tavolo) viene dall'ambiente della pagina.
- Sigillo (`client/src/Sigillo.tsx`): cerchio di ceralacca, interfaccia unica fra le schermate. Al centro il ⚙, che apre le impostazioni al centro dello schermo (ancora vuote). Aperto, il cerchio si ingrandisce in fasce di sezioni: primo giro Storia, Officina, Tavolo, poi i sottogruppi fino a 5 giri. Le sezioni chiuse mostrano il simbolo, l'aperta prende più spazio e scrive il nome. Col mouse si apre entrando nell'«area di apertura» e segue il percorso del cursore; sul telefono va a tocchi. In Plasma si plasmano voci, simboli, sottovoci, grandezza e posizione (anche fuori schermo), area di apertura, spessori, arco e stacco. Storia, Officina e Tavolo non si tolgono.
- Storia: l'ambiente dove nasce la trama, dal breve al generico. Vuoto, in road map.
- Francobolli: in Plasma «✉ Francobolli» apre l'album degli editor e delle pagine del Codex di prima (`client/src/simulazioni/francobolli.json`, foto in `client/public/francobolli/`). Nico li piazza dove vuole quella funzione e scrive nelle note cosa farne; fuori da Plasma aprono la demo.
- Prove: `test/pagine-senza-logica.test.ts`, `test/simulazioni.test.ts`.

- Icone (Nico 14/12/2026, legenda delle icone trasversali assolute): la legenda è un dato unico del back (`legenda.leggi`, file `server/legenda/icone.json`), prima azione vera del catalogo; le pagine la leggono all'avvio e chiamano le icone col codice fisso gi-XXXX. Un'icona c'è solo per strumenti, stati di un valore, rimandi fra editor e valori di gioco che compaiono in più posti; tutto il resto è testo (anche le pagine del sigillo, che chiuso mostra le iniziali). Formato: cerchio bianco, disegno scuro, perimetro neutro; colorato dalla matrioska solo per le icone-valore. Le prove controllano che pagine e simulazioni usino solo codici della legenda. Un'icona nuova passa prima dal thread della legenda. Crediti in `docs/crediti-icone.md` e nelle Impostazioni.

- Cassaforte e centralino (Nico 15/12/2026, regole A34 e B12, `specs/001-cassaforte-centralino/`): primi moduli del nucleo, solo back. La **cassaforte** (`server/nucleo/cassaforte.ts`) custodisce le chiavi cifrate in `dati/cassaforte/`; la chiave che le apre sta fuori dai dati (`CODEX_CHIAVE_CASSAFORTE`, di base `~/.codex-new-gen/chiave-cassaforte`), così una copia dei dati non porta chiavi leggibili. Il **centralino** (`server/centralino/`) tiene il registro delle connessioni (codice fisso `cn-XXXX`, servizio, spine servite, chiave, indirizzo, acceso/spento, ultimo uso) e il registro delle operazioni, e offre la ricerca comune per spina (suoni, immagini, modelli 3D) su tutte le connessioni accese, con solo licenze CC0, pubblico dominio, CC BY 3.0/4.0 e il credito già scritto. Servizi noti: Freesound (chiave), Openverse, Poly Haven, Forge (programma locale, per ora solo la prova). Azioni `cassaforte.elenco` e `centralino.*`; nessuna risponde con una chiave. Gli editor cercano asset solo da qui e non tengono chiavi proprie. Il pannello «Connessioni» nelle Impostazioni userà queste azioni (da fare, semplice e senza demo). Prove: `test/cassaforte.test.ts`, `test/centralino.test.ts`.
