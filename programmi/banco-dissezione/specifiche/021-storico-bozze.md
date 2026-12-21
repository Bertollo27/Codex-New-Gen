# 021 · Storico, annulla e bozze; linee e bambole (Banco 0.5.0)

Nico 21/12 15:57: «i punti piazzati dopo che due si sono congiunti da una linea (collo del piede) non vengono poi
inglobati nel corretto percorso delle linee. poi ho solo il manichino femminile. infine vorrei essere sicuro che il
banco salva una copia temporanea a ogni modifica. vorrei l'annulla delle modifiche e non perdere il lavoro se si chiude
di botto».

## Cosa fa

1. **Linee lungo le catene** (`ossaPresenti` in `src/scheletro/triangola.ts`): ogni catena (spalla-gomito-polso,
   anca-ginocchio-caviglia-collo del piede-punta, spalla-anca, spalle, anche) unisce i punti presenti uno dopo l'altro;
   un punto aggiunto a mano entra nel suo percorso. Vale nella vista e nella bambola accanto.
2. **Bambole come pulsanti**: una per bambola, quella del modello accesa (il menu a tendina nascondeva la maschile).
3. **Storico** (base comune, `comune/src/fascicolo.ts`): ogni salvataggio che cambia una voce tiene la versione di
   prima in `storico/<voce>/<n>.json` (le ultime 20). Azioni `<spazio>.annulla` e `<spazio>.storico`; BC-0013 se non
   c'è niente da annullare. Un salvataggio identico non entra nello storico.
4. **↶ Annulla l'ultima modifica** in Zone e pezzi e in Scheletro (e Ctrl+Z quando i passi in memoria sono finiti):
   salva ciò che è in sospeso, poi la voce torna alla versione di prima e si rilegge. Vale anche dopo una chiusura.
5. **Bozza della scelta azzurra** (`src/archivio/bozze.ts`, azioni `banco.bozza` e `banco.bozza-leggi`): 1,5 s dopo
   ogni cambiamento la scelta non registrata va in `bozze/scelta_colore.json`; alla riapertura torna con un avviso;
   registrata, messa in un pezzo o svuotata, la bozza si toglie.

Le scritture restano atomiche (file temporaneo + rinomina): una chiusura di botto non lascia file a metà.

## Fatto quando

- `comune/test/comune.test.ts`: storico, annulla una alla volta anche con un contesto nuovo, BC-0013, massimo 20,
  salvataggio identico fuori dallo storico. `test/archivio.test.ts`: bozza scritta, riletta, tolta, nome sbagliato.
- `prove/annulla-finestra.cjs` sull'orco: pennello, chiusura con SIGKILL, la scelta torna (14 punti); due pezzi,
  chiusura di botto, «↶ Annulla» toglie il secondo. `prove/bambola-finestra.cjs`: due pulsanti, la scelta resta.

## Aggiunta 0.5.1: «⚠ Non salvato» fisso

- pc2 21/12: dalle 14:58 alle 16:07 il Banco 0.4.2 non ha scritto niente (probabile limite dei 50 cm, avviso di 5 s).
  Ora se un salvataggio di punti o zone fallisce, in alto resta «⚠ Non salvato: …» finché lo stesso salvataggio non
  riesce. Prova: `prove/disegno-finestra.cjs` (fascicolo rotto per finta: l'avviso resta; rimesso a posto: sparisce).

## Aggiunta 0.5.2: il lavoro a mano non si perde; nome del punto in alto

- pc2 21/12: su Vulkaros lo scheletro dalle foto veniva dal cantiere (versione «cantiere») e risultava «da rifare»;
  ogni salvataggio dello scheletro ritoccato era rifiutato (BC-0006). Ora: la catena ha `ponte: ["cantiere"]` (i dati
  del cantiere valgono come fatti finché non c'è il calcolo vero) e la base comune salva anche se una voce a monte è
  «da rifare» (la voce salvata resta «da rifare»); blocca solo se manca o se il cancello è chiuso.
- Nico 21/12 16:28: il nome del punto che stai piazzando, grande e centrato in alto sulla vista (`#puntoInCorso`),
  con la riga d'aiuto; bordo ambra se il punto manca.
- Prove: `comune.test.ts` (a monte da rifare si salva; ponte = fatto), `prove/disegno-finestra.cjs` (nome in alto).

## Aggiunta 0.5.3: un punto storto non blocca più lo scheletro; storico generico nella base

- pc2 21/12 17:28: con la 0.5.2 ancora da installare, i punti di Vulkaros non arrivavano sul disco. Ora lo scheletro
  si salva sempre: viste, scarto e posizione delle foto mancanti si completano, un punto lontano più di 50 cm dalle foto
  si salva come ritoccato, e solo un punto senza coordinate valide resta fuori (`scartati`, con avviso nella pagina).
- Base comune: `comune/src/storico.ts` con `scriviConStorico`, `annullaFile`, `quanteVersioni` (lo storico per
  qualunque file JSON: la Bottega per catalogo e profili). Lo storico delle voci del fascicolo usa le stesse funzioni.
- Prove: `ritocco.test.ts` (lontano e incompleto si salvano, coordinate rotte scartate), `comune/test/storico.test.ts`.
