# Codex New Gen · istruzioni per l'assistente

NG segue il metodo **VibeRight**: il manifesto (comandamenti C1-C9, regole R1-R18, strada a 9 passi, pilastri,
passaporto) sta nella skill `viberight` e non si copia qui (R1). Si apre il mestiere che serve (`idea`, `demo`,
`sviluppo`, `rifinisci`, `core`, `collega`, `pilastri`, `collauda`, `migliora`, `regole`).

## Profilo del progetto

| Voce | Valore |
|---|---|
| Proprietario | Nico, in chat con Claude; conferme esplicite con card |
| Lingua e unità | Italiano per risposte, commenti, commit e interfaccia; metri e chilometri |
| Dominio | Creare e condurre campagne di giochi di ruolo sandbox, per il master e i suoi giocatori; motori vergini, ogni gioco in un pacchetto |
| Linguaggio e piattaforma | TypeScript su Node 24, React e Vite, SQLite di Node, Three.js; PC Windows del master, telefoni dal browser |
| Ruoli e strumenti | Archivio del codice: GitHub · Scheletro dell'interfaccia: Penpot · Pagine demo: artifact di Claude · Libro delle regole: Doc «Regole NG» · Specifiche: Spec Kit · Memoria: memoria del progetto Claude · Cercatore di skill: find-skills |
| Macchina di collaudo | pc2, da una copia del ramo in una cartella a parte |
| Programma precedente | Codex Mundi (`Bertollo27/codex-mundi`): pezzi ripresi ripuliti, uno alla volta (`docs/pezzi.md`) |
| Livelli attivi | Core, moduli, distretti (sei), installazione, pezzi ripresi, costituzione, cruscotto |
| Macchina minima e obiettivi | PC Windows 10, GTX 1060 6 GB, 16 GB di RAM; telefono medio-basso: Android del 2021 da 4 GB di RAM, schermo 720 × 1600, Chrome recente, rete 4G (si prova con Chrome rallentato 4× e «Fast 4G»); tempi (Nico 16/12): clic che risponde entro 0,1 s, azioni entro 0,2 s, caricamenti lunghi col sigillo d'attesa dopo 0,6 s (`docs/schede/attesa.md`); righe per file da fissare |

## Documenti (leggere prima di lavorare, aggiornare nella stessa PR: C6)

| Documento | Dove |
|---|---|
| Libro delle regole | Doc «Regole NG» https://claude.ai/artifact/5qLU8CkKtLrGArD89VYhvP (Regola 0 in testa) |
| Metodo e schede dei pezzi | `docs/metodo.md`, `docs/schede/` |
| Core e procedura di modifica | `docs/core.md`, `core.json`, `docs/schede/passaporto.md`, `docs/dipendenze.md` |
| Lingua comune, distretti e cantieri | `docs/cantieri.md` |
| Mappa di progetto e cruscotto | https://claude.ai/artifact/4BtSA943dytEVWwYik9Smu · https://claude.ai/artifact/5v7nkbLrrujVfoypdvvTL5 |
| Pilastri del programma | `docs/pilastri.md` |
| Installazione | `docs/moduli.md`, `installazione/` |
| Pezzi ripresi | `docs/pezzi.md` |
| Specifiche e costituzione | `specs/`, `docs/spec-kit.md`, `.specify/memory/constitution.md` |

## Regole di sempre di NG

- Le pagine (`client/src/`) non hanno logica e parlano solo da `client/src/server.ts`; le simulazioni stanno solo in `client/src/simulazioni/`; un'azione non è mai vera e simulata insieme (`test/pagine-senza-logica.test.ts`).
- Il core è ciò che elenca `core.json`: si cambia solo con demo, analisi, passaporto verde (`docs/schede/passaporto.md`) e conferma di Nico in chat, coi riquadri «Passaporto» e «Approvazione del core»; mai core e prova nella stessa PR (`docs/core.md`).
- Le forme dei dati di una pagina in prova stanno in `moduli/<distretto>/forme/` e entrano in `condiviso/` solo quando il processo passa nel back (CA11, `docs/cantieri.md`, `test/forme.test.ts`).
- Fuori dal core le PR con prove verdi si uniscono da sole; si chiede prima se cancellano dati o cambiano una regola decisa.
- Un cantiere lavora nella sua cartella e sul suo ramo, parla solo dalla porta; al `main` arriva solo col sì di Nico (`docs/cantieri.md`).
- Il programma non conosce nessun gioco né la campagna di Nico: tutto ciò che dipende da un gioco sta nel suo pacchetto.
- Il master non è mai bloccato: tutto automatico, rifinibile a mano (ritocco veloce o permanente) e annullabile, con impostazioni a matrioska.
- Servizi esterni e programmi locali solo dal centralino (`server/centralino/`), chiavi solo nella cassaforte; ogni programma esterno ha il suo manifesto (`installazione/`).
- Asset esterni solo CC0, pubblico dominio, CC BY 2.5/3.0/4.0, col credito. Mai mappe o immagini ufficiali (Wizards of the Coast, Mike Schley, AideDD).
- Penpot è solo scheletro (forme semplici, note brevi); le demo sono pagine fuori dal repository.
- Database: migrazioni numerate e consecutive; contenuto del mondo (`mondo_*`) separato dallo stato di gioco (`gioco_*`).
- Quando Nico deve lanciare un comando su Windows: il comando PowerShell completo, con percorsi assoluti.

## Prove

`npm test` (programma), `npm run test:3d` (Mondo 3D), `npm run typecheck`. Le stesse girano su GitHub a ogni PR.
