# Attrezzeria

> Quando leggerlo: prima di costruire, cambiare o ritirare uno strumento di NG (skill, script, comando, pulsante di
> un editor, banco di prova), o per sapere se ne esiste già uno.

Angolo del capannone con un suo dirigente, il thread «Coordinare il reparto Attrezzeria» (Nico 17/12/2026: «mettilo
nel capannone», «si perfetto»). Qui si costruiscono e si collaudano gli strumenti **senza interfaccia**: script,
pittori, convertitori, banchi. Il volto di uno strumento nelle pagine (un pulsante di un editor, una finestra) lo fa
il distretto di quella pagina, con la sua strada normale.

## Regole

Un solo originale: il manifesto di VibeRight, sezione «Strumenti e Attrezzeria» (`23-strumenti.md`: metodo in
tredici punti, forma e scopo), con le regole R19 e R20; la skill ufficio ne ha una copia generata (`08-attrezzeria.md`)
e il mestiere `attrezzo`. Qui non si copiano. In breve: prima si cerca
nel catalogo, poi fuori, solo dopo si costruisce; un attrezzo fa una cosa sola e non decide regole; una prova
ripetibile lo dichiara funzionante; codice fisso che non cambia e non si riusa.

## Catalogo

`catalogo.json` è l'elenco unico: codice fisso `ATT-0001` e seguenti, nome, famiglia, cosa fa, chi lo usa, dove sta,
forma (metodo, script, banco, revisione, servizio), scopo (produrre, controllare, organizzare, servire), stato
(idea, in prova, in uso, ritirato), reparto padrone, versione, ultima verifica. Ogni attrezzo ha la sua
cartella `<codice>/SCHEDA.md`. Il file dell'attrezzo resta dove vive (D:\NG-3D, il pacchetto delle skill,
`strumenti/` di main, il pc2, `banco/`): la scheda punta lì. Gli script 3D di D:\NG-3D tengono anche il loro codice
SCR o PRG del sotto-catalogo `indice.csv`.

## Uscita

Un motore esce verso il core; un attrezzo esce verso **la sua casa**. Il cancello «misura» vale solo per un attrezzo
che gira dentro il programma. Codice TypeScript qui dentro importa solo `server/porta.ts` e `condiviso/`; niente
dati pesanti né asset che non siano CC0 o CC BY.

## Nell'ufficio

Gli scaffali dell'Attrezzeria nel piano Capannone leggono `/mnt/project-files/ufficio/attrezzi.json`:
`{aggiornato, attrezzi:[{codice, nome, forma, stato, reparto, dove}]}`, ricavato da `catalogo.json`. Lo riscrive il
dirigente dell'Attrezzeria quando uno strumento entra, cambia stato o si ritira, poi rilancia `ufficio.py`
(procedura in `/mnt/project-files/ufficio/LEGGIMI.md`).
