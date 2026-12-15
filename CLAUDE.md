# Codex New Gen

Programma nuovo, nato il 13/12/2026, slegato dal Codex di prima (Bertollo27/codex-mundi). I pezzi del Codex di prima si riprendono copiandoli ripuliti, uno alla volta, quando servono: mai trascinarsi dietro il vecchio.

- Il proprietario, Nico, scrive in italiano: risposte, commenti nel codice, messaggi di commit e testi dell'interfaccia in italiano. Misure sempre in metri e chilometri.
- Quando Nico deve lanciare un comando su Windows, dargli il comando PowerShell completo, con percorsi assoluti.
- **Metodo (Nico 13/12/2026, `docs/metodo.md`): prima la pagina, poi il processo vero.** Le pagine si fanno e si approvano nel front (`client/src/`), plasmate da Nico nel programma stesso (modo Plasma). I processi provvisori che le fanno funzionare stanno SOLO in `client/src/simulazioni/` e rispondono alle stesse azioni, con gli stessi nomi, del back vero. Quando Nico approva una pagina, il processo si riscrive nel back (`server/azioni/`) riusando i pezzi del Codex di prima e la sua simulazione si cancella; la pagina non si tocca.
- **Il back è l'unica sede dei processi definitivi** e contiene solo ciò che è approvato. Niente logica nelle pagine: parlano solo da `client/src/server.ts`. `test/pagine-senza-logica.test.ts` lo controlla (e vieta che un'azione esista sia vera sia simulata).
- **Niente righe superflue.** Nel codice entra solo ciò che serve adesso: niente lavori lasciati a metà, segnaposto o codice «per dopo». Quello che si toglie resta nella storia di git (stato prima del metodo: ramo `archivio/back-13-12`).
- **Penpot e demo (Nico 14/12/2026).** Penpot è solo lo scheletro di pianificazione: forme semplici e indicazioni brevi (note che rimandano alle bolle della mappa glifo), niente disegni elaborati, ragionamenti lunghi o immagini. Le demo per far capire un'idea a Nico sono pagine (artifact) fuori dal repository e fuori da Penpot. Il codice vero si scrive solo dopo la sua approvazione. Dettagli in `docs/metodo.md`.
- Ogni bottone porta il nome di un'azione del catalogo (vera o simulata); senza azione è «da collegare».
- **Motori vergini e universali.** Ogni motore si iscrive al nucleo comune (profili a matrioska, ritocchi veloci e permanenti, registro con Annulla); il motore non conosce nessun gioco: quello che dipende da un gioco sta nel suo pacchetto.
- Database: nasce con il primo processo approvato che deve salvare; migrazioni numerate e consecutive; contenuto del mondo separato dallo stato di gioco.
- **Chiavi e collegamenti solo dal centralino (Nico 15/12/2026, regola A34).** Ogni servizio online o programma locale si chiama dal centralino del nucleo (`server/centralino/`), dalla spina del suo tipo di asset; le chiavi stanno solo nella cassaforte (`server/nucleo/cassaforte.ts`) e non escono mai verso pagine, telefoni, registro o file del repository. Asset esterni solo CC0, pubblico dominio, CC BY 2.5/3.0/4.0, con il credito (B12).
- Mai nel repository mappe o immagini ufficiali (Wizards of the Coast, Mike Schley, AideDD).
- PR: quando le prove passano il thread unisce da solo; chiedere prima solo se cancella dati o cambia una regola decisa.
- **Spec Kit (Nico 14/12/2026, `docs/spec-kit.md`).** Comandi `/speckit-*` per portare un lavoro approvato da specifica a piano, compiti e codice; specifiche in `specs/`. Le regole del progetto per Spec Kit stanno in `.specify/memory/constitution.md`: quando cambia una regola qui o in `docs/metodo.md`, si aggiorna anche lì nella stessa PR.
- Pezzi ripresi dal Codex di prima: elencati in `docs/pezzi.md` con da dove vengono e cosa è cambiato.
