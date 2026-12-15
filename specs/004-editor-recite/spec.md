# Specifica: Editor delle recite (mondo vivo a basso peso)

**Cartella**: `specs/004-editor-recite`
**Creata**: 15/12/2026
**Stato**: bozza, in attesa dei chiarimenti di Nico (domande D1-D3 in fondo). Niente codice prima dell'ok alla demo.
**Origine**: messaggio di Nico 15/12/2026 03:12 (thread «Progettare l'editor degli effetti grafici di NG»): mondo né frenetico né morto; routine base di tutti i PNG su recite che seguono il metronomo; postazioni come composizioni di pezzi; azioni e routine portano con sé i suoni e animano da sole i luoghi; un editor dove impostare i movimenti di più scheletri base e dell'ambiente. Regole A35-A37 (due orologi: ora del mondo nel back, metronomo della scena sui dispositivi), EF3 (gradini di carico), EF15 / PC-MAN10 (teatrino), regola di carico di Nico 11/12 (le animazioni sono le prime a saltare, mai un intoppo al cuore).

**Nome**: «recita», per non confonderla con le Scene della trama.

## I tre livelli (decisi da Nico)
1. **Routine base**: ogni categoria di PNG ha una giornata fatta di recite, che girano sul battito del metronomo. È il minimo che anima tutti i luoghi.
2. **Adattamento**: strato sopra la routine quando un PG si avvicina (alza la testa, saluta, si scosta). Poi la recita riprende.
3. **Reazioni dirette**: quando un PG agisce su un PNG o su un oggetto mobile, reagiscono, con lo stesso meccanismo del teatrino di combattimento (EF15). Gli oggetti mobili diventano parte dell'animazione.

## Scenari d'uso

### Storia 1 · Il master crea una recita (P1)
Nell'Officina il master apre l'editor delle recite, sceglie una postazione dalla libreria (es. «forgia»: forgia, incudine, secchio, mantice), vede i posti dove stanno le figure, mette in ogni posto uno scheletro base (es. fabbro U-MED all'incudine, garzone al mantice) e compone su una linea a battiti cosa fa ogni posto e ogni oggetto mobile. Preme ▶ e la vede girare in ciclo con suoni ed effetti.

**Scenari di accettazione**:
1. **Dato** una postazione con due posti, **quando** il master mette due scheletri e un ciclo di 8 battiti, **allora** l'anteprima mostra le due figure che recitano a tempo, in ciclo, senza scatti alla ripresa.
2. **Dato** un movimento con il segno «colpo» (martello sull'incudine), **quando** il segno passa, **allora** partono da soli le scintille e il suono legati a quel movimento o a quel pezzo, senza che la recita li ripeta.
3. **Dato** uno scheletro di taglia o categoria che il posto non accetta, **quando** il master prova a metterlo, **allora** l'editor lo segnala (non blocca: M24).
4. **Dato** un movimento che non esiste in libreria, **quando** il master ne ha bisogno, **allora** vede «da collegare» e può chiederlo ai Manichini (vedi D3).

### Storia 2 · La giornata di una categoria di PNG (P1)
Per ogni categoria (a matrioska: venditore › fabbro › armaiolo) il master mette in fila le recite per fascia del giorno (alba, mattina, pomeriggio, tramonto, notte), con gli spostamenti fra le postazioni. Tutti i PNG di quella categoria la ereditano; una singola scheda può cambiarla per sempre; al Tavolo la Mano del master la cambia al volo (ritocco veloce).

**Scenari di accettazione**:
1. **Dato** la giornata del fabbro, **quando** l'ora del mondo passa da mattina a pomeriggio, **allora** ogni fabbro passa alla recita della nuova fascia, camminando dalla postazione vecchia alla nuova se la pianta lo permette.
2. **Dato** un ritocco permanente sulla scheda di un fabbro (dorme alla forgia), **quando** la categoria cambia, **allora** quel fabbro resta sulla sua giornata.
3. **Dato** un luogo senza la postazione richiesta, **quando** arriva la fascia, **allora** il PNG fa la recita di riserva della categoria (es. «sta in piedi», «siede») e l'editor lo segnala nel luogo.
4. **Dato** dieci fabbri nello stesso quartiere, **quando** recitano, **allora** non sono sincronizzati fra loro (ognuno parte sfasato in modo fisso, sempre uguale su tutti i dispositivi).

### Storia 3 · Adattamento quando un PG si avvicina (P2)
Ogni recita ha poche regole di adattamento: entro N metri da un PG il PNG fa un piccolo gesto (guarda, saluta, si ferma, si scosta), poi riprende la recita al punto giusto del ciclo.

**Scenari di accettazione**:
1. **Dato** il fabbro che batte, **quando** un PG arriva a 3 m, **allora** al prossimo segno «fine» del colpo il fabbro alza la testa verso il PG e poi riprende.
2. **Dato** un PG che resta vicino, **quando** passa il tempo, **allora** il gesto non si ripete a ogni battito (una volta ogni tanto, regolabile).

### Storia 4 · Reazioni dirette alle azioni dei PG (P2)
Un'azione diretta di un PG su un PNG in recita o su un oggetto mobile della postazione (colpire il bancone, spingere, rubare, parlare) arriva dal server come evento; il regista sceglie la reazione dalla tabella delle reazioni (a matrioska: gioco › campagna › categoria › scheda) e la recita (teatrino EF15). Gli oggetti mobili reagiscono come movimenti della postazione (la merce cade, la porta sbatte).

**Scenari di accettazione**:
1. **Dato** un PG che colpisce il banco del mercante, **quando** arriva l'evento, **allora** la merce sul banco fa il movimento «cade» col suo suono e il mercante fa la reazione «sobbalzo» verso il PG.
2. **Dato** un'azione che cambia lo stato del mondo (es. il PG ruba), **quando** succede, **allora** l'esito lo decide il server; la recita mostra solo la reazione.

### Storia 5 · Peso basso al Tavolo (P1)
Le recite si vedono solo vicino ai PG; lontano scendono a solo suono e poi a niente; fuori vista non si calcola nulla. I cicli si cuociono in fotogrammi pronti. Un solo metronomo per tutte.

**Scenari di accettazione**:
1. **Dato** un quartiere con 200 PNG, **quando** i PG sono in una piazza, **allora** recitano solo quelli entro il raggio di vista; gli altri sono token fermi o niente, e il resto del Tavolo (mappa, segnalini, turni, telefoni) non rallenta.
2. **Dato** un dispositivo modesto, **quando** cala la fluidità, **allora** le recite scendono di gradino da sole (EF3) prima di qualunque altra cosa.
3. **Dato** PC, TV e telefoni, **quando** guardano la stessa forgia, **allora** il martello batte nello stesso momento su tutti (metronomo condiviso, A35-A37).

## Requisiti
- **RF-01** La recita è un asset di libreria con codice fisso (`r_…`), nella filiera comune (Da rivedere/Approvato, voti, prova di peso EF13).
- **RF-02** Una recita è fatta di: una postazione (codice della composizione di pezzi), i posti (presi dalla postazione: dove sta la figura, verso dove guarda, categorie e taglie ammesse), un ciclo di N battiti con una traccia per ogni posto e una per ogni oggetto mobile, regole di adattamento, recita di riserva.
- **RF-03** Ogni battito di una traccia può far partire un movimento della libreria dei Manichini (o, per un oggetto mobile, un movimento o un cambio di stato del pezzo). Effetti e suoni NON stanno nella recita: stanno sui segni dei movimenti (SU3, PC-MAN10) e sui pezzi (EF10, SU4), così si definiscono una volta sola. La recita può solo spegnerne uno o cambiarlo per quella recita (ritocco).
- **RF-04** Le recite a due o più posti usano la carta a due attori «chi / verso chi» (EF1) e la sincronizzazione sui segni del teatrino.
- **RF-05** La giornata è un dato della categoria di PNG (matrioska di categorie), con recite per fascia (le 5 fasi dell'asse «ora») e spostamenti; si eredita, si ritocca per sempre sulla scheda, al volo con la Mano del master (nucleo comune: profili e ritocchi).
- **RF-06** Cosa fa un PNG adesso lo decide il server dall'ora del mondo, dalla giornata e dalle presenze; la fase dentro il ciclo la calcola ogni dispositivo dal metronomo (riferimento dato dal server). La recita non cambia mai lo stato del mondo.
- **RF-07** Gradini di carico propri delle recite, nello stesso ordine comune (EF3): figura viva → fotogrammi pronti del ciclo → token fermo con solo suono → niente. Raggio in metri regolabile per profilo (spento · leggero · pieno).
- **RF-08** Sfasamento fisso per ogni PNG ricavato dal suo codice, uguale su tutti i dispositivi.
- **RF-09** Banco di prova comune (EF4): fondo a caselle, postazione, scheletri, ▶ ciclo, selettore potenza, «avvicina un PG» per provare l'adattamento, «Prova un'azione» per provare una reazione.
- **RF-10** Export/import come ogni editor di asset (PC-MAN2): la recita esce come file con manifest, così si può scrivere o correggere anche da un'IA.

## Criteri di riuscita
- **CR-01** Una recita semplice (un posto, ciclo di 4-8 battiti, una postazione già in libreria) si crea in meno di 5 minuti.
- **CR-02** Con 15 recite di base (forgia, cucina, bancone, spazzare, legna, ronda, bere, sedersi, chiacchierare in due, pescare, lavare, scrivere, pregare, dormire, stare in piedi) almeno 8 luoghi su 10 di una città hanno vita senza lavoro a mano.
- **CR-03** Sul PC del master (GTX 1060) 60 PNG in recita viva + 200 a gradini bassi non fanno scendere il Tavolo sotto i 50 fotogrammi al secondo; sul telefono modesto le recite si spengono prima di qualunque rallentamento della mappa.
- **CR-04** Fuori dal raggio dei PG il costo delle recite è zero (nessun calcolo per figura).
- **CR-05** Sincronia fra dispositivi entro un decimo di secondo sullo stesso segno.

## Entità
- **Recita** (asset, `r_…`): postazione, posti, ciclo a battiti, tracce, adattamenti, riserva, scheda d'uso (categorie, luoghi, fasce, tag delle variabili).
- **Postazione** (asset di Pezzi e trame: composizione): pezzi disposti + posti d'uso + oggetti mobili.
- **Giornata** (dato della categoria di PNG, ritoccabile sulla scheda): fascia → recita, spostamenti.
- **Regola di adattamento**: distanza in metri, gesto, ogni quanto.
- **Tabella delle reazioni** (pacchetto del gioco, a matrioska): tipo di azione del PG → reazione del PNG / dell'oggetto.

## Casi limite
- Postazione occupata da un altro PNG: il secondo prende la riserva o la postazione libera più vicina dello stesso tipo.
- PNG coinvolto in una scena o uno scontro: la recita si sospende, la scena/lo scontro comandano; finita, riprende.
- Cambio di fascia mentre un PG parla con il PNG: la recita aspetta la fine del dialogo.
- Pausa della scena: si fermano le recite (e la musica), non il mondo.

## Ipotesi
- I movimenti vengono dalla libreria dei Manichini (convertitore 3D→2D e regole 2D); servono movimenti «di mestiere» in più (battere, mescolare, spazzare, segare, versare, sedersi, appoggiarsi), con i segni.
- I posti stanno nella postazione (la postazione «sa» dove si sta per usarla), da concordare con Pezzi e trame.
- Gli spostamenti fra postazioni sono percorsi semplici sulla pianta (Luogo), camminata della figura.
- Il motore del tempo dà la fascia; le presenze (PC4) dicono in che luogo è il PNG; questa specifica non le cambia.

## Fuori da questa specifica
- Intelligenza dei PNG, bisogni, simulazione continua: esclusi per scelta di Nico.
- Dialoghi (editor delle Scene), esiti delle azioni (server/regole), grafica dei movimenti (Manichini), effetti e suoni (loro editor).

## Domande di chiarimento (blocco unico per Nico)
- **D1** · [NEEDS CLARIFICATION] Dove vivono le recite al Tavolo: solo nella BM dettagliata (Luogo), anche nella Zona (città intera) a gradini bassi, o anche sull'Atlante?
- **D2** · [NEEDS CLARIFICATION] Dove si scrive la giornata della categoria: dentro l'editor delle recite (linguetta «Giornate»), oppure nella scheda del tipo di PNG con l'editor delle recite che la mostra?
- **D3** · [NEEDS CLARIFICATION] Quando manca un movimento di mestiere: lo si chiede sempre ai Manichini (dal 3D), oppure l'editor delle recite permette 3-5 pose chiave a mano che diventano un movimento nuovo in revisione nella libreria dei Manichini?
