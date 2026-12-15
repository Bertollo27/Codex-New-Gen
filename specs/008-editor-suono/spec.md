# Specifica: Editor del suono

**Cartella**: `specs/008-editor-suono`
**Creata**: 15/12/2026
**Stato**: pagina in prova con le simulazioni (fase 2 del metodo), da approvare da Nico
**Origine**: decisioni di Nico del 14-15/12/2026 nel thread «Progettare l'orchestra e l'editor del suono di NG» (schema a tre strati, «una nostra orchestra», aggiunta degli strumenti un campione alla volta, revisione degli asset, zone separate, ricerca da dentro il programma, licenze B12), punti comuni DO1-DO6 col thread del direttore d'orchestra, regole RV1-RV7 della revisione. Demo: «Editor del suono di NG» (artifact).

## Scenari d'uso
### Storia 1 · Una libreria di strumenti campionati, nota per nota (P1)
Gli strumenti sono ordinati per famiglia. Per ogni strumento la tastiera mostra ogni nota dell'estensione: campione vero (verde), trasportato da un vicino fino a 3 semitoni (giallo), buco (rosso). Si cercano campioni fuori, si ascoltano e si aggiungono uno alla volta allo strumento voluto, con la nota letta dal titolo o scelta a mano.
### Storia 2 · Spartiti (P1)
Ogni spartito ha tonalità, tempo e metro, una zona di clima (umore, tensione, colori), sezioni con cadenza ed energia, ruoli con gli strumenti ammessi e la tensione da cui entrano.
### Storia 3 · Il direttore d'orchestra con gusto (P1)
Carattere a 4 manopole (Pazienza, Sensibilità, Fantasia, Rispetto dei momenti) con i profili Discreto, Cinematografico, Teatrale e le voci che ne derivano. Prova con i tag di scena: il direttore ricava il clima, sceglie lo spartito più vicino, non cambia prima delle sezioni minime né senza un vantaggio sufficiente, cambia subito solo per gli strappi, e scrive il perché di ogni cambio, anche di quelli lasciati cadere.
### Storia 4 · Effetti sonori sulle entità (P1)
Libreria di effetti presi fuori e carte QUANDO · COSA · DOVE · COME: quando succede, quale suono, quanto è precisa (gioco › campagna › tipo › area › scheda › nodo di quest › Mano), volume, ciclo, distanza in metri (base 6 m). «Cerca un suono per questa carta» aggiunge l'effetto e lo assegna.
### Storia 5 · Momenti clou e passaggio graduale (P1)
Brani registrati con tonalità, tempo, durata, attacco e coda. Un momento lega un brano a qualcosa, con la sua precisione e il suo «quando»; «subito» = strappo. Il passaggio si vede fase per fase: avvicinamento, attacco, brano, rientro, con intensità e spiegazione.
### Storia 6 · Ricerca, revisione e crediti (P1)
La ricerca passa dal centralino (spina «suoni»): prima l'anteprima, poi Aggiungi, Scarta (solo per questa ricerca) o Scarta per sempre. Ogni asset nuovo entra «in revisione», usabile subito, col segno dove è usato: pollici su e giù (il giù chiede un motivo), al decimo voto decide la maggioranza, 5 a 5 è pareggio e la strada fino all'asset pulsa; il master approva o boccia con un clic. I crediti si scrivono da soli; un asset bocciato ne esce.

## Requisiti
- **RF-01** Una pagina, tool `suono` su `officina-suono`: zone Musica dal vivo (Strumenti · Spartiti · Direttore), Effetti, Momenti clou, più Crediti; mixer dei tre strati sempre in fondo, fuori dall'area che scorre.
- **RF-02** Azioni simulate (`client/src/simulazioni/suono.ts`): `suono.leggi`, `suono.strumento.aggiungi|crea`, `suono.spartito.salva`, `suono.direttore.imposta|ascolta|ricomincia`, `suono.effetto.aggiungi`, `suono.carta.salva|togli`, `suono.brano.aggiungi`, `suono.momento.salva|togli|passaggio`, `suono.mixer.imposta`, `revisione.vota|decidi`.
- **RF-03** Azioni vere usate così come sono: `centralino.cerca` (spina suoni) e `centralino.scarta`.
- **RF-04** Solo licenze CC0, pubblico dominio, CC BY 2.5, 3.0 e 4.0 (B12), controllate anche all'aggiunta; un asset già preso non si prende due volte.
- **RF-05** Codici fissi: `st_` strumenti, `p_` campioni, `sp_` spartiti, `s_` effetti, `c_` carte, `b_` brani, `m_` momenti.
- **RF-06** Icone solo dalla legenda (cerca, prova, elimina, annulla, impostazioni, quando, area, pollici).

## Aggiunta del 15/12: librerie scaricate
- **RF-07** Servizio locale «Librerie scaricate» del centralino (spina suoni): una cartella del PC con un pacchetto per sottocartella (`pacchetto.json` con nome, autore, licenza, fonte); la ricerca legge `indice-suoni.json` e risponde una nota alla volta; l'ascolto passa da `/api/libreria`, che serve solo audio di quella cartella.
- **RF-08** `strumenti/librerie/importa.ts`: legge gli SFZ dei pacchetti con licenza ammessa, scrive l'indice e compone gli strumenti dell'orchestra (suono tenuto, estensione più ampia, una nota per campione a velocità media), tutto in revisione.
- **RF-10** Partitura come base dell'ambiente musicale (Nico 15/12): la vista Spartiti mostra i brani della libreria e la partitura di quello scelto (un rigo per strumento, note, dinamiche, articolazioni), disegnata da opensheetmusicdisplay (BSD-3, caricata solo quando serve) dal file MusicXML dell'asset. I MIDI aspettano la conversione. Eccezione: la tastiera degli strumenti, che fa sentire i suoni uno a uno.
- **RF-11** Effetti sonori dalla filiera (Nico 15/12, RV8): «Aggiungi» di un effetto chiama l'azione vera `effetto.archivia`: 1 fonte (licenza ricontrollata alla fonte, dizionario dei sinonimi), 2 analisi tecnica misurata dall'analizzatore audio del back sul file scaricato (se non può, i dati della fonte e «non misurato»), 3 tag dalla lista chiusa con la sicurezza, 4 nome NG `effetti-sonori/<categoria>/<nome>` e codice fisso `es-`, 5 revisione nell'anagrafe comune. I passi restano in `<nome>.filiera.json` (`asset.filiera`). La simulazione `suono.effetto.aggiungi` non c'è più.
- **RF-12** Campioni dalla filiera (Nico 15/12): ogni nota degli strumenti passa dai 5 passi (`server/librerie/campioni.ts`): fonte (pacchetto, SFZ, licenza), analisi (analizzatore audio senza il giudizio sui LUFS assoluti + intonazione rispetto alla nota dichiarata: ±25 centesimi ok, oltre 50 stonata, l'ottava conta come armonico, niente altezza per timpani, campane, glockenspiel e tamburi; volume rispetto alle note vicine, oltre 6 dB dubbio, oltre 12 no; coda di silenzio dubbia solo oltre 1,5 s; bocciate senza analisi; stesso file in due strumenti = due asset), tag dalla lista chiusa, nome `campioni/<strumento>/<nota>` e codice `ca-`, revisione (le bocciate restano bocciate). `strumenti/librerie/ripassa-campioni.ts` ripassa le note già entrate (`--rifai` le rimisura con regole nuove); l'importatore lo lancia alla fine. La tastiera segna le note da guardare; «Passi» in tabella.
- **RF-13** Ascolta e commenta (Nico 15/12): note di valutazione legate all'asset intero o a un punto (secondi dell'audio o battuta della partitura), nell'anagrafe comune (migrazione librerie 002, azioni asset.commenti / asset.commenta / asset.commento.togli). Componente `AscoltaCommenta`: lettore con i segni delle note sulla linea del tempo, N = nota qui, spazio = suona/ferma. Montato su effetti sonori e spartiti; i brani clou arrivano col thread del direttore (libreria «brani», con la mappa battute→secondi).
- **RF-09** Archivio degli spartiti (Nico 15/12): spina «spartiti» e servizio locale «Spartiti scaricati» (`indice-spartiti.json`); `strumenti/librerie/importa-spartiti.ts` legge le raccolte (brani.json, schede RDF di Mutopia o file MIDI/MusicXML) con la licenza controllata brano per brano, e ne ricava metro, tonalità e tag di epoca e genere. «Archivia» (`spartito.archivia`, azione vera) copia il brano in `dati/librerie/spartiti/<genere>/` e lo registra nell'anagrafe comune (libreria `spartiti`, codici `sp-`), in revisione e col credito; lo stesso brano non entra due volte. Si scarica da `/api/asset`. Fonte online **Wikimedia Commons** (servizio `wikimedia`, senza chiave): MIDI con l'ascolto che ne ricava Commons; «Scarica» richiede il brano al servizio (`dettagli`), ricontrolla la licenza e salva il file. I tag del clima arrivano col vocabolario dei mood (DO7) quando Nico lo approva.

## Fuori da questa specifica
- Analisi tecnica e accoglienza automatica dei campioni (RV8, ST8: in attesa di Nico).
- Il vocabolario dei mood sulle entità (DO7-DO9, del thread del direttore): i tag di scena qui sono provvisori.
- Il suono vero dell'orchestra (lettore SFZ) e il motore del Tavolo che sceglie le carte: arrivano col back.
- Dove vivono le librerie nella navigazione (aperto).
