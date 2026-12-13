# Codex New Gen

Programma nuovo, nato il 13/12/2026, slegato dal Codex di prima (Bertollo27/codex-mundi). I pezzi del Codex di prima si riprendono copiandoli ripuliti, uno alla volta, quando servono: mai trascinarsi dietro il vecchio.

- Il proprietario, Nico, scrive in italiano: risposte, commenti nel codice, messaggi di commit e testi dell'interfaccia in italiano. Misure sempre in metri e chilometri.
- Quando Nico deve lanciare un comando su Windows, dargli il comando PowerShell completo, con percorsi assoluti.
- **Tutti i processi stanno nel back.** Il server è l'unico giudice: regole, calcoli, motori, salvataggi. Il front mostra e manda azioni, niente altro. `test/front-senza-logica.test.ts` lo controlla.
- **Si parte dal front (metodo Plasma, `docs/metodo.md`).** Nico dispone tasselli (icone, figure, bottoni, pannelli) nel programma stesso; la disposizione è un dato salvato dal server. Ogni bottone porta il nome di un'azione del catalogo (`server/azioni/`); senza azione è «da collegare».
- **Motori vergini e universali.** Ogni motore si iscrive al nucleo comune (profili a matrioska, ritocchi veloci e permanenti, registro con Annulla); il motore non conosce nessun gioco: quello che dipende da un gioco sta nel suo pacchetto.
- Migrazioni del database numerate e consecutive; contenuto del mondo separato dallo stato di gioco.
- Mai nel repository mappe o immagini ufficiali (Wizards of the Coast, Mike Schley, AideDD).
- PR: quando le prove passano il thread unisce da solo; chiedere prima solo se cancella dati o cambia una regola decisa.
- Pezzi ripresi dal Codex di prima: elencati in `docs/pezzi.md` con da dove vengono e cosa è cambiato.
