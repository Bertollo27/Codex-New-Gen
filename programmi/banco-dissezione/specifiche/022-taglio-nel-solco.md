# Specifica 022: taglio nel solco a catena dopo la scansione

**Da**: Nico, 21/12/2026 18:52 («così com'è perfetto, manca pochissimo ma si riprende a mano in un secondo con il tool a
pennello. se funziona bene ovunque potrebbe diventare il metodo default da lanciare a catena via script») e 19:00 («la
fase iniziale del processo dovrebbe partire con il dissettore: rendere riconoscibili i vari pezzi e taggarli»).

## Cosa entra

1. **Taglio nel solco** (`src/colore/solco.ts`, `tagliaNelSolco`): taglio minimo sul grafo dei triangoli fra due semi
   («dentro» = il pezzo, «fuori» = il vicino), dentro una regione. Tagliare un lato costa la sua lunghezza × e^(−6·solco),
   dove il solco è la piega verso l'interno fra le normali (lisciate 3 giri sui vicini); minimo l'1% del lato mediano.
   Flusso massimo di Dinic, senza ricorsione. È lo script provato su Harley (`prove/taglio-solco/`), stesso risultato:
   12.500 triangoli su 12.500, in 0,5 s.
2. **Catena dopo la scansione** (`catenaNelSolco`): per ogni tipo della scansione (non pelle, non «da classificare») il
   seme sono i triangoli del tipo sopra il 60° percentile di sicurezza, a gruppi collegati (fino a 4, almeno lo 0,1% dei
   triangoli, tra 30 e 800); la regione è la scatola del seme allargata del 4,2% dell'altezza; il «fuori» sono gli altri
   tipi ben visti (sopra la mediana) più il bordo della scatola (1%). Dentro il taglio il tipo; i triangoli del tipo
   rimasti fuori prendono il tipo dei vicini (mai quello da cui sono stati tolti), sennò «da classificare».
3. **Da guardare**: se la mediana del solco sui lati del bordo è sotto 0,3 il taglio non sta in un solco: i suoi triangoli
   si segnano e un pezzo che ne ha almeno un quarto prende «· da guardare» nel nome; l'avviso dice quanti sono.
4. **Spenta di base dal 22/12** (Nico: nata prima del riconoscitore, sui modelli di studio non ha mai migliorato i pezzi):
   la scansione entra coi suoi pezzi come sono. Interruttore `banco.taglioNelSolcoAutomatico` = «si» nella memoria della
   pagina per riaccenderla; il taglio a mano (punto 5) e lo script `taglio-tutti` restano. Accesa, parte da sola quando
   la scansione entra (una volta per scansione, come prima); se il taglio fallisce si usano i pezzi
   della scansione come prima. Ogni pezzo porta il passo `{ azione: 'taglio_solco', da_guardare }`.

5. **Correzione a due pennellate** (Ritocco): «🖌 Pennello» un po' del pezzo (azzurro), «✂ Vicino» un po' del pezzo
   accanto (arancio), poi «✂ Nel solco»: il taglio fra i due (scatola dei due semi allargata del 4,2%) diventa la scelta
   azzurra, da ritoccare e mettere nel pezzo giusto con «⤵». I semi sono i triangoli che toccano un punto pennellato.
   Ctrl+Z torna alla scelta di prima. Se il pezzo era già staccato (nessun lato di bordo) lo prende tutto, senza dubbi.

## Fatto quando

- Prove pure (`test/solco.test.ts`): su un tubo con una strozzatura il taglio cade nella strozzatura e il solco è alto;
  senza strozzatura il taglio si segna «da guardare»; semi vuoti o sovrapposti fermati col motivo; la catena riporta il
  pezzo al solco e i triangoli tolti non tornano al pezzo; il nome prende «· da guardare».
- Su Bryvora (834.046 triangoli) la catena fa 28 tagli in 18 s.

- Nella finestra (`prove/solco-finestra.cjs`, orco): due pennellate, «✂ Nel solco» prende la fascia intera in 30 ms,
  Ctrl+Z torna indietro, nessun errore.

## Poi

- Misure dei pezzi per osso rispetto alla base 0 (formato pezzi-misure/1, concordato col thread della base 0).
