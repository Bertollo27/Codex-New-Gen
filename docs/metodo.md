# Metodo: prima la pagina, poi il processo vero

> Quando leggerlo: prima di fare una pagina, una simulazione o un processo vero. Il metodo generale è quello di
> VibeRight (skill `viberight`, strada a 9 passi); qui c'è solo com'è fatto in NG. Deciso da Nico il 13/12/2026; lo
> stato prima del metodo è nel ramo `archivio/back-13-12`, quello prima di VibeRight in `archivio/pre-viberight`.

## Le tre parti in NG
1. **Pagine** (`client/src/`, fuori da `simulazioni/`): disegnano e mandano azioni per nome, niente altro. Parlano col
   programma solo da `client/src/server.ts`.
2. **Simulazioni** (`client/src/simulazioni/`): processi provvisori con lo stesso nome e la stessa forma delle azioni
   vere. Salvano i dati nel banco del server (`dati/banco/<chiave>.json`).
3. **Back** (`server/azioni/` e il resto del core): i processi veri, solo quelli approvati.

`client/src/server.ts` decide chi risponde: se l'azione è nel catalogo del back va al server, se no alla sua
simulazione. La pagina non lo sa.

## Il giro di una pagina (passi 2-7 della strada)
1. Scheletro su Penpot: forme semplici e note brevi che rimandano al nodo della mappa di progetto, niente immagini.
2. Demo: una pagina (artifact) fuori dal repository, con dati finti e note.
3. Ok di Nico, anche a blocchi.
4. La pagina entra in NG con le simulazioni; Nico la prova e la ritocca finché la approva.
5. Il processo si riscrive nel back riprendendo i pezzi del Codex di prima (`docs/pezzi.md`), passa dal filtro del
   mestiere `rifinisci` e, se tocca il core, dalla procedura di `docs/core.md`. La simulazione e la sua prova si
   cancellano nella stessa PR; la pagina non si tocca.

## Schede dei pezzi
Ogni pezzo del programma ha una scheda breve in `docs/schede/`: cosa fa, perché, decisioni di Nico. Si aggiorna nella
stessa PR che cambia il pezzo.

| Scheda | Quando leggerla |
|---|---|
| [Server e simulazioni](schede/server-e-simulazioni.md) | quando si aggiunge un'azione vera o simulata, o si tocca l'avvio del server |
| [Sigillo d'attesa e tempi](schede/attesa.md) | quando un pezzo carica a lungo, o si toccano i tempi di risposta |
| [Ingresso «Le mie campagne»](schede/ingresso.md) | quando si tocca l'ingresso o la scelta della campagna |
| [Telecomando e albero delle pagine](schede/telecomando.md) | quando si tocca la navigazione fra le pagine, l'orologio del telecomando o i pannelli liberi |
| [Il suono nel telecomando](schede/suono-telecomando.md) | quando si tocca la schermata Musica della pulsantiera o i tool rapidi del suono in Officina |
| [Kit comune degli editor](schede/kit-editor.md) | prima di costruire un editor o un pannello che galleggia sopra le pagine |
| [Temi e movimento](schede/temi.md) | prima di dare colori, caratteri, cornici, ombre o animazioni a un pezzo dell'interfaccia |
| [Tool a bolle e Bacheche](schede/bolle-e-bacheche.md) | quando si tocca Mappa, Glifo o le Bacheche di Tavolo e Officina |
| [Legenda delle icone](schede/legenda-icone.md) | prima di usare o aggiungere un'icona |
| [Cassaforte e centralino](schede/cassaforte-centralino.md) | quando si collega un servizio esterno o un programma locale |
| [Database e anagrafe delle entità](schede/database-anagrafe.md) | quando si tocca il file della campagna, le migrazioni o i codici delle entità |
| [Nucleo comune dei motori](schede/nucleo-motori.md) | quando si scrive o si iscrive un motore |
| [Indietro e Annulla comuni](schede/indietro-annulla.md) | quando si tocca la navigazione fra le schermate, un tasto rapido o il registro con Annulla |
| [Telefoni al tavolo, profili e amici](schede/telefoni-e-profili.md) | quando si toccano giocatori, dispositivi, inviti o la sessione |
| [Scheda delle variabili (Situazione)](schede/situazione.md) | quando si toccano assi, parole di stato o forzature |
| [Motore del tempo](schede/tempo.md) | quando si tocca l'orologio, il calendario o lo scorrere del tempo |
| [Librerie degli asset e analisi audio](schede/librerie-asset.md) | quando si importano o si controllano asset |
| [Note e chat con Claude](schede/note-e-chat.md) | quando si tocca il pannello delle note o si leggono le note di Nico |
