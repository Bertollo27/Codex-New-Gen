# Capannone dei motori

> Quando leggerlo: prima di scrivere, provare o misurare un motore di NG (relazioni, voci e fama, crescita dei PNG,
> mestieri, mercato, routine, politica…), o prima di portarne uno nel core.

Deciso da Nico il 17/12/2026 (card «Approvi il capannone dei motori con queste regole verso main?», risposta «Sì, come
proposto»). Il capannone è l'ambiente dove si progettano **solo motori**: nascono subito nel back, senza pagine né
demo, e ne escono solo dopo test, verifica di funzionamento, misura e ottimizzazione. Poi passano dal filtro anti vibe
coding ed entrano in `main`. Dirigente: il thread «Dirigere il capannone dei motori». Proposta e inventario:
https://claude.ai/artifact/48tjdPZnMZAAhFh9nMFZQW

## Dove sta

Cartella `moduli/capannone/` sul ramo `distretto/capannone`; un motore in lavorazione ha il ramo
`cantiere/capannone-<motore>`. Le Prove su GitHub girano già a ogni push su questi rami.

| Cartella | Cosa contiene |
|---|---|
| `motori/<motore>/` | il motore in forma definitiva: codice, profili di base, `SCHEDA.md` con le regole decise da Nico |
| `banco/` | il banco di prova: seme, scenari, giro a scatti, sonde, misure, obiettivi, esiti |
| `test/` | prove veloci (scenari piccoli) che girano su GitHub |
| `forme/` | forme dei dati provvisorie, solo tipi (regola CA11) |
| `attrezzi/` | l'Attrezzeria: catalogo unico degli strumenti e una scheda per attrezzo |
| `progetto/` | flusso e cartellino di ogni motore coi suoi quattro cancelli (`lavori.md`) |

## Le otto regole verso main

1. Il capannone usa il core e non lo modifica mai: parla solo dalla porta (`server/porta.ts`) e legge i tipi di
   `condiviso/` (`test/cantieri.test.ts`). Quello che manca alla porta va in `chiede` di `modulo.json`.
2. Niente pagine, simulazioni o demo: un motore nasce già nella forma che avrà nel core.
3. Si scrive codice solo su regole decise da Nico (citate nella `SCHEDA.md` del motore); i numeri «da tarare»
   diventano profili, e li tara il banco.
4. Quattro cancelli in fila, segnati sul cartellino in `progetto/lavori.md`: **test** (prove singole verdi),
   **funzionamento** (sonde verdi sugli scenari), **misura** (tempi sul pc2 dentro `banco/obiettivi.json`),
   **ottimizzazione** (rifatta finché la misura non è verde).
5. Uscita: con i quattro cancelli verdi il motore va al core in una PR sola, coi riquadri «Passaporto» e
   «Approvazione del core» e la conferma di Nico in chat. Per un motore la demo del core è **il rapporto del banco**.
6. Entrato nel core, il motore resta sotto il banco: il giro notturno del reparto Collaudo lo rimisura e segnala se
   peggiora.
7. `main` entra nel capannone solo con una PR di riallineamento a parte, mai mescolata al lavoro.
8. I distretti chiedono i motori al capannone (le routine per le recite, il mercato per le botteghe…); il capannone
   non fa interfacce.

## Attrezzeria

Angolo del capannone per gli strumenti senza interfaccia (script, pittori, convertitori, banchi, skill), con un suo
dirigente: il thread «Coordinare il reparto Attrezzeria» (Nico 17/12/2026). Catalogo e schede in `attrezzi/`
(`attrezzi/LEGGIMI.md`). Valgono le regole 1-3 qui sopra; la differenza è l'uscita: un attrezzo non va al core ma
alla **sua casa** (D:\NG-3D, il pacchetto delle skill, `strumenti/` di main, il pc2), e il file può restare dove già
vive. Il volto nelle pagine lo fa il distretto della pagina.

## Il banco di prova

```
npm run banco -- --scala 500 --giorni 1
```

Opzioni: `--scala` (50, 500, 5000, 50000 PNG), `--giorni` o `--scatti`, `--seme` (stesso seme = stesso mondo),
`--motori` (elenco separato da virgole, di base tutti quelli iscritti al banco). Il rapporto si legge a schermo e
finisce in `banco/esiti/AAAA-MM-GG.jsonl` (sul pc2, non nel repository). Le misure pesanti (5000 PNG e oltre, un
mese) si fanno solo sul pc2, la macchina minima; su GitHub girano le prove veloci di `test/`.

**Giornale condiviso e paese di prova.** `gira()` apre un solo giornale dei fatti per il giro
(`dati/capannone/<campagna>.db`) e lo passa ai motori in `mondo.giornale`: chi lo usa vede subito i fatti degli
altri (stessa connessione, stessa `versione`). È il pezzo del passo 6 «tutto insieme»; i motori che ancora aprono un
giornale loro (crescita, mercato, mestieri, politica) vanno portati qui quando entrano nel giro comune.
Il **paese** (`banco/motori/paese.ts`, gira sempre per primo) è un attrezzo comune, non un motore: scrive sul giornale
condiviso, con `da = 'paese'`, la vita del villaggio di prova (un fatto ogni 20 abitanti a ogni scatto, 0-3
testimoni, metà con un familiare della vittima fra chi sa, metà dei generi gravi segreti; generi e frequenze in
`FREQUENZE`). Due regole:
1. il cancello «misura» di un motore si giudica sul giro **paese + motore** (il paese conta una volta, e ogni motore
   misura solo il proprio lavoro: la riga col suo nome nel rapporto); alla fine conta il giro **tutto insieme**;
2. il carico del paese non si alleggerisce per far passare un motore: se cambia, si scrive qui con la PR.

**Salto di un giorno** (Nico, 17/12/2026 sera): l'obiettivo di 0,6 s vale per il **singolo motore** (giro paese +
motore). Con più motori insieme non c'è limite: il banco lo misura sempre e cerchiamo di tenerlo basso; sopra 1,5 s
la prova resta verde ma scrive una nota in `banco/esiti/da-ottimizzare.jsonl` (con i giorni per motore), che il
dirigente porta in lista in `progetto/lavori.md`. Scatto (50 ms) e mese (20 s) restano obiettivi veri anche insieme.

Cambi del carico dei motori sul banco (si scrivono qui e nella SCHEDA del motore):
- **politica, 17/12** (accordo col dirigente, PR della lettura leggera): la lettura a freddo di una coppia nuova
  (fazione → persona) passa da una a ogni scatto a **una all'ora**; le letture dei «PG» e fra fazioni restano a ogni
  scatto. Al tavolo quasi tutte le letture passano dalla memoria delle coppie; la lettura a freddo resta per misurarla.

**Collaudo sul pc2** (reparto Collaudo, si lancia quando lo dice Nico): `banco/collaudo-pc2.ps1` prepara una copia
pulita di `distretto/capannone` in `C:\Users\nicob\Desktop\DOUNGEON MASTER\prove-collaudo\capannone` (SSD) e lancia
in ordine: ogni motore da solo col giornale (500 PNG, un mese), tutti insieme (500 PNG, un mese), tutti insieme
(5000 PNG, un giorno) e la ripetibilità (stesso seme due volte, stessa impronta). Il resoconto finisce in
`banco/esiti/collaudo-<data>.json`; `-Breve` fa la stessa cosa con tre giorni invece di un mese. Un motore nuovo
iscritto al banco va aggiunto anche all'elenco delle prove dello script.
