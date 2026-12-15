# Specifica: Libreria dei materiali nel core

**Data**: 15/12/2026 · **Origine**: filiera dei materiali del modulo «mondo 3D» (PR 58-60), approvata da Nico il
15/12 alle 21:05 («Ok la filiera mi sembra buona. Procedi con pietra e fieno»). Libreria pulita da capo (Nico 15/12
20:34): niente asset vecchi.

## Cosa fa

La libreria dei materiali entra nel file comune delle librerie (`dati/librerie.codex`, migrazione 003), fuori da ogni
campagna, con lo stesso calcolo provato nel modulo:

- **RF-1** Scheda del materiale: codice `ms-`, nome, ricetta, origine, stile (mondo, resa), misura, dove, assi con i
  valori (codice `mv-` unico in tutta la libreria, base, cosa cambia, dove), esclusioni a coppie, sa fare.
- **RF-2** I codici che mancano li dà la libreria; un codice `mv-` di un altro materiale è rifiutato.
- **RF-3** Le combinazioni non si salvano: si calcolano. Campo d'uso = incrocio dei «dove» della scheda e dei valori;
  vuoto in un campo = senza uso; le esclusioni tolgono le coppie che non vanno insieme.
- **RF-4** Prova della libreria: errori di catalogazione, rilievi che la ricetta non sa ancora fare, avvisi dei campioni.
- **RF-5** Copertura per uso su due campi del dove (di base ceto × condizione).
- **RF-6** Scelta al tavolo: una combinazione fissa per gruppo di forme, versione A/B/C per forma.
- **RF-7** Revisione per valore (approvato, rilievo suo, fuori, da rivedere): cambia per sempre la regola del valore e
  resta quando la scheda si risalva.
- **RF-8** Campioni: il core dice cosa cuocere e tiene cosa hanno misurato. La cottura (Blender) resta nel modulo.
- **RF-9** Le parole del dove sono della libreria (tabella `parole_dove`), con la base neutra e le parole di ordine e
  condizione degli assi della situazione; il master ne aggiunge.

## Azioni

`materiale.elenco`, `.leggi`, `.salva`, `.combinazioni`, `.copertura`, `.scegli`, `.per`, `.decidi`,
`.campioni.lavoro`, `.campioni.registra`, `.parole`, `.parola`.

## Fuori

La pagina dei materiali (resta nel modulo, che passerà a queste azioni), la cottura dei campioni, le schede JSON del
modulo (le carica il modulo con `materiale.salva`).

## Controllo

`test/materiali.test.ts`. Confronto una tantum sulle tre schede del modulo (assi, pietra, paglia e fieno): stessi
conti, stessa prova, stesse combinazioni, copertura, scelte e lavoro dei campioni del modulo.
