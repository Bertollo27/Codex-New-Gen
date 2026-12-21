# Specifica 001: il banco di scultura (motore, archivio, finestra)

**Da**: Nico, 21/12/2026. 05:50 «è necessario costruire un banco di scultura per interfacciarsi con lo scultore»;
05:52 «un ambiente adatto da aggiungere poi al dissettore o affiancarlo, e al pittore»; 05:54 «devi solo fare
l'ambiente con lo scultore, l'integrazione è futura. Parti solo dalla base comune» e «vorrei poter commentare con lui
e modificare io le superfici»; 06:58 pannelli per strumento; 07:00 amalgamare i corpi; 07:05 «metti tutto»; 07:13
«Stira» e «per il resto va bene, puoi portarlo nel banco»; card delle 07:13: programma a sé sulla base comune.
Demo approvata: https://claude.ai/artifact/SDXCxRe6hJYTwQRio1Z6UL

## La ricetta (`scultura-ricetta/1`)

Un file JSON: nome, **griglia** (angolo `lo`, nodi `n`, passo in metri; x = 0 nel nodo centrale, per lo specchio),
raccordo con la base, passata d'amalgama (passate, forza), **tagli** piani (sotto/sopra una quota, anche solo oltre
una x), colori dei gruppi, **volumi di base** e **masse**. Ogni massa: id fisso, nome, tipo (`ell` centro e
semiassi; `fuso` fra due attacchi A e B con larghezza e spessore; `caps` capsula), rotondità, raccordo, gruppo,
famiglia, **parole** con cui Nico la chiama in chat, «netta», «spenta». Le masse si scrivono per il lato sinistro.

## Cosa fa

1. **Motore** (`src/motore/`): campo di distanza sulla griglia; base tenuta finché non cambia; masse fuse col loro
   raccordo; tagli; passata d'amalgama che salta le masse nette; ritocchi in uno strato a parte; superficie a
   «surface nets» con, per ogni vertice, la massa sotto e la maschera. Gira in un Web Worker: la finestra non si
   blocca; le anteprime dei gesti saltano i passaggi intermedi se il mouse corre più del motore.
2. **Pennelli** (16 tipi di pennellata): gonfia, sgonfia, argilla, stendi, amalgama, strato, appiattisci, taglio,
   spigolo, solco, liscia, tira, proboscide, maniglia (estrusore e «Stira»), maschera (anche svuota/inverti). Ogni
   tratto si rigioca uguale (stessa foto del campo per tratto).
3. **Archivio** (`src/laboratorio/`): sculture `SCU-nnnn`, versioni una per file, chat; scritture atomiche della base
   comune; registro in fondo, solo aggiunte.
4. **Regole dello scultore**: verbo italiano (gonfia, sgonfia, amalgama, stacca, stendi) + masse dal gesto o dalle
   parole della ricetta (famiglia inclusa) → versione proposta da tenere o annullare; altrimenti «lo passo a Claude».
5. **Finestra**: elenco masse e versioni, maniglie e cursori, 20 strumenti col loro pannello (valori ricordati,
   «Valori di partenza»), chat con puntine e frecce, «Versione prima» in trasparenza, «Trasforma in ricetta»,
   riferimento sovrapposto, sezione con misure e taglio della vista, righello; tasti Ctrl+Z, `[` `]`, F.

## Errori

BS-0001 ricetta illeggibile o di formato sconosciuto · BS-0002 griglia · BS-0003 massa · BS-0004 scultura
sconosciuta · BS-0005 versione sconosciuta (o la prima da annullare) · BS-0006 pennellata · BS-0007 messaggio ·
BS-0008 archivio rotto · BS-0009 interno. Più quelli della base comune (BC-0001 dato non valido, BC-0009 azione).

## Prove

`test/motore.test.ts` (busto vero a 5 mm: superficie chiusa e simmetrica, pennelli, maschera, strato che non cresce,
amalgama che non abbassa, rigioco identico, specchio, passata d'amalgama, traduzione) e `test/archivio.test.ts`
(codici, versioni, annullamento, le tre correzioni di Nico del 21/12, passaggio a Claude, errori col codice).
