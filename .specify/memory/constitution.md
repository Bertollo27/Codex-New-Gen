<!--
Rapporto di allineamento
- Versione: 1.6.0 → 2.0.0 (16/12/2026): NG segue il metodo VibeRight; fonti = AGENTS.md e Doc «Regole NG»; Plasma tolto, le pagine in prova hanno note e chat.
- Versione: 1.5.1 → 1.6.0 (16/12/2026): cruscotto dei cantieri aggiornato dai thread (CA10).
- Versione: 1.5.0 → 1.5.1 (16/12/2026): cartelle e rami di distretti e cantieri, sei distretti.
- Versione: 1.4.0 → 1.5.0 (16/12/2026): distretti, tre livelli core › distretto › cantiere (CA7-CA9).
- Versione: 1.3.1 → 1.4.0 (16/12/2026): progetto del cantiere con diagramma di flusso e registro dei lavori (CA6).
- Versione: 1.3.0 → 1.3.1 (16/12/2026): la lingua la decide il core, i cantieri chiedono spiegando la necessità (Nico).
- Versione: 1.2.1 → 1.3.0 (16/12/2026): principio VIII «Cantieri modulari» (docs/cantieri.md, decisioni di Nico del 16/12).
- Versione: 1.2.0 → 1.2.1 (15/12/2026): l'approvazione del core passa da una conferma in chat (A44 corretta da Nico).
- Versione: 1.1.1 → 1.2.0 (15/12/2026): principio VII «Core protetto» e struttura per l'installer passo passo (A44-A46, M29).
- Versione: 1.1.0 → 1.1.1 (15/12/2026): ammessa anche la CC BY 2.5 (B12, scelta di Nico).
- Versione: 1.0.0 → 1.1.0 (15/12/2026): aggiunta in «Dati, asset e chiamate» la regola del centralino (A34, B12).
- Versione: modello vuoto → 1.0.0 (prima stesura, 14/12/2026)
- Principi: ripresi dal Doc «Regole NG» e da AGENTS.md, nessuna regola nuova.
- Modelli da tenere allineati: .specify/templates/plan-template.md (Constitution Check),
  spec-template.md, tasks-template.md: leggono questo file, nessuna modifica necessaria.
-->

# Costituzione di Codex New Gen

Questa costituzione NON inventa regole: è lo specchio (VibeRight R2) di quelle già decise da Nico
nel Doc «Regole NG» e in `AGENTS.md`, perché i comandi di Spec Kit (`/speckit-*`) le controllino a ogni
specifica, piano e lista di compiti. NG segue il metodo VibeRight (comandamenti C1-C9, regole R1-R18,
strada a 9 passi): il manifesto sta nella skill `viberight` e qui non si copia. Se le fonti cambiano,
questo file si aggiorna nella stessa PR. In caso di dubbio vince il Doc «Regole NG».

## Principi

### I. Italiano e misure metriche
Specifiche, piani, compiti, commenti nel codice, messaggi di commit e testi dell'interfaccia
si scrivono in italiano. Misure sempre in metri e chilometri, mai miglia o piedi. Quando Nico
deve lanciare un comando su Windows gli si dà il comando PowerShell completo, con percorsi
assoluti.

### II. Prima la pagina, poi il processo vero (NON NEGOZIABILE)
Le pagine si fanno e si approvano nel front (`client/src/`) dopo la demo approvata; ogni pagina in
prova ha il tutorial e il pannello «Note» per note e chat con Claude (M27, M28). I processi
provvisori stanno SOLO in `client/src/simulazioni/` e rispondono alle stesse azioni, con gli
stessi nomi, del back vero. Approvata una pagina, il processo si riscrive nel back
(`server/azioni/`) riusando i pezzi del Codex di prima e la simulazione si cancella nella stessa
PR; la pagina non si tocca. Codice vero solo dopo l'ok di Nico: una specifica senza la sua
approvazione resta una proposta.

### III. Il back è l'unico giudice (NON NEGOZIABILE)
Regole, calcoli, motori e salvataggi stanno nel back. Le pagine mostrano e mandano azioni per
nome, parlando solo da `client/src/server.ts`; ogni bottone porta il nome di un'azione del
catalogo (vera o simulata), senza azione è «da collegare». `test/pagine-senza-logica.test.ts`
lo controlla e vieta che un'azione esista sia vera sia simulata.

### IV. Niente righe superflue
Nel codice entra solo ciò che serve adesso: niente lavori a metà, segnaposto o codice «per
dopo». Quello che si toglie resta nella storia di git. Un compito di `/speckit-tasks` che
prepara qualcosa «per il futuro» non va fatto.

### V. Motori vergini e universali
Ogni motore si iscrive al nucleo comune (profili a matrioska, ritocchi veloci e permanenti,
registro con Annulla) e non conosce nessun gioco: quello che dipende da un gioco sta nel suo
pacchetto. Il master vede e può tutto.

### VI. Pezzi ripresi ripuliti, uno alla volta
I pezzi del Codex di prima (Bertollo27/codex-mundi) si copiano ripuliti quando servono, mai
trascinandosi dietro il vecchio, e si elencano in `docs/pezzi.md` con da dove vengono e cosa è
cambiato.

### VII. Core protetto (NON NEGOZIABILE)
Il core è ciò che elenca `core.json` (il back approvato). Il codice in prova lo usa attraverso
le azioni del catalogo ma non lo modifica. Una PR che tocca il core si unisce solo dopo la
conferma di Nico in chat, con il riquadro «Approvazione del core» legato alla versione approvata
(Guardia del core, obbligatoria su `main`); mai insieme a modifiche alle simulazioni. Una richiesta di modifica al
core segue `docs/core.md`: demo in prova, analisi (perché, cosa tocca, rischi, alternative), PR
al core. Un piano o una lista di compiti che tocca il core lo dice in chiaro e separa quei
compiti in una PR a sé.

### VIII. Cantieri modulari
Ogni progetto di NG è un cantiere: cartella `moduli/<nome>/`, ramo `cantiere/<nome>` e manifesto
`modulo.json` (`docs/cantieri.md`). Un cantiere tocca il core e gli altri moduli solo con la lingua
comune (azioni, eventi, codici fissi coi prefissi nell'elenco unico, forme in `condiviso/`) e dalla
porta del core. Strada: idea, demo, ok di Nico, sviluppo sul ramo, collaudo, collegamento; il
collegamento a `main` si unisce solo dopo il sì di Nico in chat e rende il modulo protetto come il
core. La lingua la decide il core: i cantieri chiedono spiegando la necessità, il core decide la parola e
la restituisce. Una specifica o un piano di un cantiere elenca le parole che usa e offre e i bisogni che chiede.
Ogni cantiere è guidato dal suo progetto (`progetto/flusso.md` e `lavori.md`, CA6): una specifica o un
piano cita i passi del flusso che tocca, e cambiare i passi chiede il sì di Nico.
I cantieri si raggruppano in distretti (CA7-CA9): tre livelli core › distretto › cantiere. Il distretto
coordina i cantieri del suo campo e tiene la lingua interna (col suo prefisso), le regole del campo, il
flusso comune e i processi usati da almeno due cantieri; nel core entra solo il suo contratto approvato.
Un processo sale al distretto quando serve a un secondo cantiere, al core quando serve a un secondo distretto.
Un distretto sta in `moduli/<distretto>/` sul ramo `distretto/<distretto>`; un cantiere in
`moduli/<distretto>/cantieri/<cantiere>/` sul ramo `cantiere/<distretto>-<cantiere>`.
Il cruscotto dei cantieri lo aggiornano i thread (CA10): nella stessa PR scrivono nel manifesto `adesso` e
le demo vive col loro thread, e dopo l'unione rilanciano il generatore e ripubblicano.

## Dati, asset e chiamate

- Il database nasce con il primo processo approvato che deve salvare; migrazioni numerate e
  consecutive; contenuto del mondo separato dallo stato di gioco.
- Struttura per l'installer passo passo: ogni programma esterno che il back lancia ha il suo
  manifesto in `installazione/moduli/`, nella stessa PR in cui il back comincia a usarlo
  (`docs/moduli.md`, `test/installazione.test.ts`). L'installer vero si costruisce alla fine.
- Chiamate a dati e asset ottimizzate: percorsi diretti e prevedibili, codici fissi che non
  cambiano se un asset si rinomina o si sposta, niente ricerche inutili.
- Mai nel repository mappe o immagini ufficiali (Wizards of the Coast, Mike Schley, AideDD).
- Chiavi e collegamenti solo dal centralino del nucleo: le chiavi stanno nella cassaforte e non escono
  mai verso pagine, telefoni, registro o file del repository; asset esterni solo CC0, pubblico dominio,
  CC BY 2.5/3.0/4.0, con il credito (Nico 15/12/2026, regole A34 e B12).

## Flusso di lavoro

- Penpot è solo lo scheletro di pianificazione; le demo per Nico sono pagine (artifact) fuori
  dal repository. Le specifiche di Spec Kit (`specs/`) descrivono solo ciò che Nico ha già
  approvato o sta per approvare.
- Ogni PR fa passare `npm test` e `npm run typecheck`. Quando le prove passano il thread unisce
  da solo; si chiede prima solo se la PR cancella dati o cambia una regola decisa.

## Governo

La costituzione segue il Doc «Regole NG» e `AGENTS.md` e non li sostituisce. Si modifica solo
quando cambia una regola decisa da Nico, nella stessa PR che cambia quelle fonti, alzando la
versione (maggiore: principio tolto o ribaltato; minore: principio o sezione aggiunti;
correzione: parole più chiare). I comandi `/speckit-plan` e `/speckit-analyze` controllano ogni
piano contro questi principi; una violazione va giustificata nel piano o il piano si cambia.

**Versione**: 2.0.0 | **Ratificata**: 2026-12-14 | **Ultima modifica**: 2026-12-16
