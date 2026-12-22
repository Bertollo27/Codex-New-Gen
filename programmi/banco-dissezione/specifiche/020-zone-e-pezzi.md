# Specifica 020: zone e pezzi (seconda consegna dell'interfaccia)

**Da**: Nico, 21/12/2026 06:37 («in zone dal disegno posso selezionare la zona e aggiungerne aggiuntive; il disegno delle
zone si aggiorna; sul modello zone ingrandibili; dopo il riconoscitore rifinitura a mano con strumenti soliti e conferma
della divisione; divisi tutti i pezzi si classificano in gruppi e tag»), 06:41 («già qui si può catalogare con i tag»),
06:45 («automatizzerei… i pezzi ancora da classificare, poi una schermata di review con un pennello… scansionato a pezzi
l'intero modello»). Formato della scansione concordato col thread dello studio dei pezzi.

## Cosa entra

1. **Scansione a pezzi** (pezzi-proposta/1, voce «pezzi_proposta»): per ogni triangolo, nell'ordine comune, tipo, sicurezza
   e zona del corpo. Entra col modello se accanto c'è `<chiave>.pezzi_proposta.json`, o con «Importa analisi…»; si
   controlla tutta prima di salvarla (`src/colore/proposta.ts`). La stessa scansione non si importa due volte.
2. **Pezzi da rivedere**: la scansione diventa un pezzo per ogni tipo dentro ogni zona del corpo («stivale · gambe»), con
   materiale «da taggare» (la pelle «pelle»), senza i triangoli mai visti; una volta sola per scansione.
3. **Disegno**: le sette zone del corpo (testa, busto, braccia, mani, gambe) sono riquadri cliccabili: grigio senza pezzi,
   azzurro da rivedere, verde confermata. «+ Zona in più» aggiunge una zona (mantello, arma…).
4. **Revisione di una zona**: sceglierla inquadra i suoi pezzi; sul modello si vedono solo loro, ognuno col suo colore,
   anche sopra la texture. Il ritocco usa gli attrezzi di sempre (pennello, colore, fino ai margini…): la scelta azzurra
   va nel pezzo giusto con «⤵» e lascia gli altri pezzi; «✓ Registra» fa un pezzo nuovo della zona. «✓ Conferma la
   divisione» segna la zona in verde; un ritocco dopo la riapre.
5. **Gruppi e tag** su ogni pezzo: gruppo (Corpo, Vestito, Armatura, Accessorio) e tag liberi. Si salvano con le zone
   (zone-colore/1, campi facoltativi `corpo`, `gruppo`, `tag`, `confermate`, `corpi_extra`).
6. **Meno cose assieme**: vista, confronto, lente, margini e pattern chiusi sotto voci a scomparsa.

## Fatto quando

- Prove pure (`test/proposta.test.ts`): pezzi per zona del corpo e materiali giusti, mai visti fuori, incerti contati;
  proposte sbagliate fermate col motivo; ingresso accanto al modello e con «Importa analisi» una volta sola; zone con
  corpo, gruppo e tag accettate, valori sbagliati rifiutati.
- Prova nella finestra (`prove/zone-finestra.cjs`) sull'orco con una scansione finta: 7 zone da rivedere sul disegno; il
  busto mostra i suoi 2 pezzi; pennello + «⤵» sposta i triangoli; gruppo, tag e conferma restano dopo la riapertura.

## Aggiunta 0.4.1: la scansione parte da sola

- All'apertura di un modello senza la voce «pezzi_proposta» il Banco scrive il lavoro **scansione/1** del riconoscitore
  (concordato col thread del riconoscitore il 21/12): cartella nuova `riconoscitore/_scansione/<codice>-<ms>/` nel
  fascicolo con `info.json` per ultimo (`tipo`, `formato`, `chiave`, `modello` = percorso del file nella libreria,
  `nfacce`; facoltativo dal 22/12 `scheletro` = `{spazio: "banco", punti: {nome: [x, y, z]}}` se il fascicolo ha lo
  scheletro: coordinate della scena glTF × la scala del Banco, 0,01 sopra 20 unità d'altezza, 0,001 sopra 200) e lo
  chiede a `/lavoro`. Il riconoscitore legge da sé il .glb nell'ordine dei triangoli del Banco e risponde
  nella stessa cartella con `<codice>.pezzi_proposta.json` e, per ultimo, `fatto.json` (o `{errore}`).
- La pagina ripassa ogni 10 s per 30 minuti, con lo stato nel riquadro della revisione («Intanto puoi lavorare»):
  il master non aspetta. Arrivata, la proposta si controlla (forma e numero di triangoli) ed entra nella voce.
- Riconoscitore spento: il lavoro resta nella cartella (lo prende quando si accende) e per 30 minuti non se ne chiede un
  altro. Errore del riconoscitore: la scansione si ferma col suo testo e «↻ Riprova la scansione».
- «↻ Rifai la scansione» chiede un lavoro nuovo anche se la voce c'è già; la stessa proposta non si applica due volte.
- Prove: `test/scansione.test.ts` (giro completo, spento, errore, lunghezza sbagliata) e `prove/scansione-finestra.cjs`
  (riconoscitore finto: 14 pezzi da rivedere senza toccare niente).

## Aggiunta 0.5.3: il modello a livelli per la libreria

- Nico 21/12 17:24: «in libreria quando un pezzo viene diviso dal dissettore il modello viene sempre caricato nella
  versione a livelli». Quando l'ultima zona con pezzi è confermata (o con «🗂 Salva a livelli» da «Tutto il modello»),
  la pagina costruisce `<nome>.livelli.glb` e il Banco lo scrive accanto al posto d'origine del modello (azione
  `banco.livelli`, scrittura atomica, solo file glTF binari).
- Forma (`banco-livelli/1`, concordata col banco dello scultore il 21/12): un nodo per gruppo (Corpo, Vestito, Armatura,
  Accessorio, Da classificare), una maglia per pezzo col suo nome, extras del pezzo `{zona, materiale, tag}`, extras
  della scena `{formato, banco: <codice>}`; i triangoli fuori da ogni pezzo vanno in «Resto» sotto «Da classificare».
  Triangoli, UV e materiali sono quelli del file originale; un pezzo diviso fra più maglie è un nodo con una maglia per parte.
- La libreria apre il `.livelli.glb` al posto dell'originale, che intanto è incamerato nel fascicolo.
- Prove: `archivio.test.ts` (dove va il file, solo .glb), `prove/zone-finestra.cjs` (15 livelli, tag e gruppo negli extras).

## Fuori (prossime consegne)

- Superfici col foglio aspirato, verifica e approvazione; Riepilogo spezzato con le schede.
