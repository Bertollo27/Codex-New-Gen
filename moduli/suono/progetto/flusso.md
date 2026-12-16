# Flusso del cantiere «suono»

Dal primo campione all'ultima nota al Tavolo, in tre corsie (Orchestra, Partiture, Audio registrati) e otto fasce.
Approvato da Nico «in linea di massima» il 16/12/2026; le decisioni ancora aperte sono in `lavori.md`.
Pagina interattiva ricavata da qui (non lo sostituisce): https://claude.ai/artifact/DQR7y7dqp3o5KKxxPYU9nn

## Chi opera (legenda fissa, CA6)

| Chi opera | Quando | Segno |
|---|---|---|
| Utente | solo il master o il giocatore | forma tonda, ocra |
| Utente + Codex | l'utente sceglie, il Codex propone o esegue | rettangolo ocra bordato di scuro |
| Codex | automatico | rettangolo scuro |
| IA | l'IA collegata | esagono rosso mattone |

Le frecce tratteggiate sono ritorni: il ciclo misura-correggi (F13 → F12) e le partiture nuove del compositore (F27 → F23).

## Diagramma

```mermaid
flowchart TB
  subgraph R0["Fonti"]
    direction LR
    F1["F1 · Registrazioni di misura"]:::insieme
    F2["F2 · Campioni liberi"]:::insieme
    F3["F3 · Spartiti liberi"]:::insieme
    F4["F4 · Brani registrati"]:::insieme
    F5["F5 · Effetti liberi"]:::insieme
  end
  subgraph R1["Accoglienza"]
    direction LR
    F6["F6 · Filiera dei campioni"]:::codex
    F7["F7 · Taglio e scarto"]:::codex
    F8["F8 · Licenza brano per brano"]:::codex
    F9["F9 · Ingresso audio"]:::insieme
    F10["F10 · Analizzatore audio"]:::codex
  end
  subgraph R2["Costruzione"]
    direction LR
    F11["F11 · Impronta"]:::codex
    F12["F12 · Accordatore"]:::codex
    F13["F13 · Misura e correggi"]:::codex
    F14["F14 · MIDI in MusicXML"]:::codex
    F15{{"F15 · Porta in partitura"}}:::ia
    F16["F16 · Correggi"]:::insieme
  end
  subgraph R3["Catalogo"]
    direction LR
    F17(["F17 · Ascolto e voto"]):::utente
    F18["F18 · Capacità"]:::codex
    F19["F19 · Partitura DO11"]:::insieme
    F20["F20 · Tag a faccette"]:::insieme
    F21(["F21 · Revisione a voti"]):::utente
  end
  subgraph R4["Librerie"]
    direction LR
    F22["F22 · Libreria Strumenti"]:::codex
    F23["F23 · Archivio Partiture"]:::codex
    F24["F24 · Libreria Brani"]:::codex
    F25["F25 · Libreria Effetti"]:::codex
  end
  subgraph R5["Musica"]
    direction LR
    F26{{"F26 · Impronta di stile"}}:::ia
    F27{{"F27 · Compositore"}}:::ia
    F28(["F28 · Momenti clou"]):::utente
    F29["F29 · Carte sonore"]:::insieme
  end
  subgraph R6["Direzione"]
    direction LR
    F30["F30 · Clima della scena"]:::codex
    F31["F31 · Direttore col gusto"]:::codex
    F32["F32 · Regia degli effetti"]:::codex
  end
  subgraph R7["Tavolo"]
    direction LR
    F33["F33 · Orchestra che suona"]:::codex
    F34["F34 · Mixer a 4 strati"]:::codex
    F35(["F35 · Mano del master"]):::utente
  end
  F1 -->|solo numeri| F11
  F2 --> F6
  F6 --> F7
  F7 -->|banco note| F12
  F11 --> F12
  F12 --> F13
  F13 -.->|corregge| F12
  F13 --> F17
  F17 --> F18
  F18 --> F22
  F3 --> F8
  F8 -->|MIDI| F14
  F8 -->|MusicXML| F19
  F14 --> F19
  F15 --> F19
  F19 --> F23
  F4 --> F9
  F5 --> F9
  F9 --> F10
  F9 -->|da trascrivere| F15
  F10 --> F16
  F16 --> F20
  F20 --> F21
  F21 -->|brani| F24
  F21 -->|effetti| F25
  F24 -->|brani clou| F26
  F23 --> F27
  F26 --> F27
  F27 -.->|nuove| F23
  F24 --> F28
  F25 --> F29
  F23 -->|partiture| F31
  F22 -->|capacità| F33
  F30 -->|clima| F31
  F28 -->|attacco e coda| F31
  F29 --> F32
  F31 -->|note| F33
  F33 --> F34
  F32 -->|ambiente, puntuali| F34
  F28 --> F34
  F35 -->|ritocchi| F34
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

I codici sono fissi: un passo tolto lascia il suo codice libero per sempre. Le PR del cantiere citano il passo su cui lavorano.

| Codice | Passo | Fascia · corsia | Cosa fa | Riceve | Passa a | Chi opera | Stato | Parte (thread) |
|---|---|---|---|---|---|---|---|---|
| F1 | Registrazioni di misura | Fonti · Orchestra | Strumenti veri suonati bene, anche protetti: se ne prendono solo numeri (attacco, tenuta, vibrato, timbro), mai il suono. Garanzie: Il file di misura non entra mai nella libreria né nel programma. | Registrazioni di riferimento, etichettate per registro, forza, articolazione, ambiente, esecutore. (da —) | Impronta dello strumento (solo numeri). (a F11) | Utente + Codex: Tu scegli e carichi i riferimenti; il Codex li misura. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F2 | Campioni liberi | Fonti · Orchestra | Note singole registrate da fonti libere (CC0, pubblico dominio, CC BY con credito). Iowa: uso libero, credito all'Università dell'Iowa. Garanzie: Licenza ammessa (B12); Etherealwinds Harp è CC BY, non CC0. | Pacchetti scaricati dal centralino o dalla cartella delle librerie del pc2. (da —) | Campioni grezzi con fonte, licenza e credito. (a F6) | Utente + Codex: Tu cerchi e scegli; il Codex scarica, controlla la licenza e mette il codice. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F3 | Spartiti liberi | Fonti · Partiture | Partiture già scritte: MusicXML o MIDI. 1520 brani già archiviati sul pc2. Garanzie: The Session esclusa (vieta l'IA); PDMX va controllato brano per brano. | Ricerca dal programma, uguale a quella dei suoni. (da —) | Spartito grezzo con licenza brano per brano. (a F8) | Utente + Codex: Tu cerchi e scegli; il Codex scarica e ricontrolla la licenza. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F4 | Brani registrati | Fonti · Audio registrati | Musica registrata libera, per i momenti clou e come modello di stile. Garanzie: Solo licenze ammesse; CC BY con credito automatico. | Ricerca dal programma o cartella del Codex di prima. (da —) | Audio con licenza e credito. (a F9) | Utente + Codex: Tu cerchi e scegli; il Codex scarica. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F5 | Effetti liberi | Fonti · Audio registrati | Passi, porte, fuoco, folla, gabbiani: suoni brevi o sottofondi in ciclo. Garanzie: Chiave di Openverse sul pc2 da reinserire. | Ricerca dal programma (centralino) o file propri. (da —) | Audio con licenza e credito. (a F9) | Utente + Codex: Tu cerchi e scegli; il Codex scarica. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F6 | Filiera dei campioni | Accoglienza · Orchestra | Ogni campione viene misurato: altezza vera contro nota dichiarata, volume rispetto agli altri dello stesso strumento. Garanzie: Intonazione (YIN), volume contro la mediana; non si normalizza tutto a -18. | Campioni grezzi. (da F2) | Campioni con esito ok, dubbio o no. (a F7) | Codex: Tutto automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F7 | Taglio e scarto | Accoglienza · Orchestra | Si toglie il silenzio iniziale (i campioni VCSL ne hanno 0,3 s), si scartano le note doppie e quelle con cali di volume dentro la tenuta. Garanzie: Inizio sul primo suono vero; ripiego su un'altra forza o sulla nota accanto. | Campioni misurati. (da F6) | Banco delle note pulito: per ogni nota e forza, il campione buono. (a F12) | Codex: Tutto automatico, con la regola di ripiego scritta. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F8 | Licenza brano per brano | Accoglienza · Partiture | Ogni spartito ricontrolla la licenza alla fonte prima di scaricarlo. Garanzie: Licenza ammessa; formato riconosciuto. | Spartiti grezzi. (da F3) | MusicXML pronti, oppure MIDI da convertire. (a F14, F19) | Codex: Tutto automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F9 | Ingresso audio | Accoglienza · Audio registrati | Canale unico per tutti gli audio registrati. La filiera propone se è brano o effetto, il master conferma. Garanzie: La filiera automatica gira sempre; il master rivede sopra il suo esito. | Brani ed effetti scaricati. (da F4, F5) | Audio smistati: Tieni brano, Tieni effetto, Scarta. (a F10, F15) | Utente + Codex: Il Codex propone brano o effetto; tu confermi o scarti. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F10 | Analizzatore audio | Accoglienza · Audio registrati | Misure tecniche di ogni audio, con ffmpeg dal centralino. Garanzie: Volume fra -24 e -12 LUFS, picco sotto -1 dBTP, niente clipping, silenzi ai bordi sotto 0,3 s, click del ciclo sotto -30 dB. | Audio smistati. (da F9) | Righe ok, dubbio o no per ogni misura. (a F16) | Codex: Tutto automatico (ffmpeg). | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F11 | Impronta | Costruzione · Orchestra | Le misure dello strumento vero, per registro e forza. Garanzie: Stesse misure sul riferimento e sullo strumento costruito, così si possono confrontare. | Registrazioni di misura. (da F1) | Una scheda di numeri per registro e forza. (a F12) | Codex: Tutto automatico. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F12 | Accordatore | Costruzione · Orchestra | Dal banco delle note e dall'impronta costruisce lo strumento: tenuta in ciclo, legato senza riattacco, coda vera della nota, smorzo per gli strumenti che si spengono da soli. Fatti flauto, violino, tromba, clarinetto, pianoforte. Garanzie: Taratura del volume fra strumenti fissata qui, non al Tavolo. | Banco delle note e impronta. (da F7, F11, F13) | Strumento in formato SFZ, una scheda per registro e forza. (a F13) | Codex: Tutto automatico; tu intervieni solo dal voto. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F13 | Misura e correggi | Costruzione · Orchestra | Suona la melodia universale (scala lenta, note lunghe piano e forte, staccato, frase, estremi), misura la distanza dal vero e corregge. Ripete finché non si avvicina. Garanzie: Distanza dal riferimento; niente scatti né buchi di volume. | Strumento costruito. (da F12) | Strumento candidato con la sua distanza misurata. (a F12, F17) | Codex: Ciclo automatico: si ferma quando la distanza non scende più. | in corso (provato fuori da NG) | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F14 | MIDI in MusicXML | Costruzione · Partiture | Gli spartiti MIDI (Mutopia, Commons) diventano partiture leggibili, un rigo per strumento. Garanzie: Le parti hanno il nome di uno strumento della libreria o una riassegnazione. | MIDI. (da F8) | MusicXML con part-name italiano. (a F19) | Codex: Tutto automatico. | da fare | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F15 | Porta in partitura | Costruzione · Partiture | Un bottone sul brano registrato: separa gli strumenti, trascrive le note, ricava le battute. Provato sul valzer di Chopin (somiglianza armonica 84%). Garanzie: La trascrizione su mix intero è debole: prima si separa. | Brano registrato. (da F9) | Partitura con mappa dei battiti. (a F19) | IA: Lo avvii tu col bottone sul brano; separazione e trascrizione le fanno modelli (Demucs, Basic Pitch) sul PC. | in corso (provato fuori da NG) | Compositore: «Progettare il gusto musicale del direttore d'orchestra» (compositore) |
| F16 | Correggi | Costruzione · Audio registrati | Corregge da solo quello che l'analizzatore segna: volume a -18 LUFS, silenzi tagliati, giunta del ciclo. Garanzie: Il prima resta salvato; il master sente il confronto. | Audio con esiti dubbi. (da F10) | Audio corretto, con il prima accanto per il confronto. (a F20) | Utente + Codex: Il Codex corregge; tu senti prima e dopo e tieni o scarti. | da fare | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F17 | Ascolto e voto | Catalogo · Orchestra | Lo strumento entra «in revisione» ed è usabile subito; dopo i voti viene promosso o bocciato. Garanzie: Il voto vale per la versione; il pareggio chiede un verdetto. | Strumento candidato. (da F13) | Strumento approvato, con la versione. (a F18) | Utente: Solo tu: ascolti e voti. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F18 | Capacità | Catalogo · Orchestra | Ogni strumento si scompone in capacità con i tag: strumento, registro, nota, forza, articolazione (legato, staccato, glissato, tenuto) e i loro tempi. È quello che il direttore pesca. Garanzie: Ogni combinazione esiste o ha una regola del vicino scritta. | Strumento approvato. (da F17) | Indice delle capacità a codici fissi. (a F22) | Codex: Tutto automatico. | da fare | Accordatore: «Progettare il gusto musicale del direttore d'orchestra» (accordatore) |
| F19 | Partitura DO11 | Catalogo · Partiture | La forma comune di tutta la musica: un rigo per strumento con note, entrate, dinamiche, articolazioni, e accanto i dati per il direttore. Garanzie: Ogni parte corrisponde a uno strumento della libreria. | MusicXML (scaricati, convertiti o trascritti). (da F8, F14, F15) | Partitura con tonalità, modo, bpm, metro, sezioni con cadenze, ruoli con soglia di tensione, mood. (a F23) | Utente + Codex: Il Codex compila i dati del direttore; tu li ritocchi nell'editor a partitura. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F20 | Tag a faccette | Catalogo · Audio registrati | La filiera mette i tag da una lista chiusa, ognuno con la sua sicurezza; il master li spegne o ne aggiunge. Garanzie: Brani: tonalità e tempo obbligati. Effetti: categoria obbligata. | Audio analizzati. (da F16) | Tag confermati, tolti, aggiunti, scritti nel passo. (a F21) | Utente + Codex: Il Codex mette i tag con la sicurezza; tu li confermi, spegni o aggiungi. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F21 | Revisione a voti | Catalogo · Audio registrati | Come per gli strumenti: in revisione ma usabile, poi promosso o bocciato. Commenti su un punto in secondi o battute. Garanzie: Dieci voti, la maggioranza decide. | Audio con tag. (da F20) | Audio approvato. (a F24, F25) | Utente: Solo tu: voti e commenti. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F22 | Libreria Strumenti | Librerie · Orchestra | Strato esterno a tutte le campagne: ogni campagna accende gli strumenti con i due tag di stile (pezzo e resa). Garanzie: Codice fisso che non cambia se si rinomina o si sposta. | Strumenti approvati e le loro capacità. (da F18) | Strumenti pronti, con peso in memoria. (a F33) | Codex: Archivio automatico; tu accendi gli strumenti per campagna. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F23 | Archivio Partiture | Librerie · Partiture | Tutte le partiture, scaricate o composte, con il campo direttore. Garanzie: Suonabili con soli strumenti veri: oggi 0 di 1520, con riassegnazioni 913. | Partiture DO11. (da F19, F27) | Partiture cercabili per clima, ruoli, strumenti. (a F27, F31) | Codex: Archivio automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F24 | Libreria Brani | Librerie · Audio registrati | Brani registrati per i momenti clou. Garanzie: Mappa dei battiti accanto al brano. | Brani approvati. (da F21) | Brani con tonalità, tempo, attacco, climax, coda. (a F26, F28) | Codex: Archivio automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F25 | Libreria Effetti | Librerie · Audio registrati | Effetti sonori per oggetti, luoghi, creature, gesti. Garanzie: Volume uniforme fra gli effetti. | Effetti approvati. (da F21) | Effetti con categoria, tag, cicli puliti. (a F29) | Codex: Archivio automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F26 | Impronta di stile | Musica · Partiture | Dai brani clou si ricava come suona un mood (strumenti, ritmo, armonie); i voti di Nico spostano i pesi. Più avanti un modello addestrato. Garanzie: Da validare su più brani insieme a Nico. | Brani clou trascritti e voti. (da F24) | Impronta per tag. (a F27) | IA: Un modello ricava l'impronta; i tuoi voti spostano i pesi. | da fare | Compositore: «Progettare il gusto musicale del direttore d'orchestra» (compositore) |
| F27 | Compositore | Musica · Partiture | Compone o varia partiture con gli strumenti della libreria, misura la distanza dal modello e corregge. Modulo facoltativo con setup guidato. Garanzie: Ciclo misura-correggi; Nico ascolta e vota. | Partiture, impronta di stile, strumenti. (da F23, F26) | Partiture nuove nell'archivio. (a F23) | IA: Compone l'IA (motore del compositore); tu ascolti e voti. | in corso (provato fuori da NG) | Compositore: «Progettare il gusto musicale del direttore d'orchestra» (compositore) |
| F28 | Momenti clou | Musica · Audio registrati | Un brano legato a luogo, oggetto, entità o nodo di quest, con la sua specificità nella matrioska. Garanzie: Tonalità e tempo noti, per il ponte del direttore. | Brani clou. (da F24) | Momento pronto a partire, col suo attacco e la sua coda. (a F31, F34) | Utente: Tu scegli il brano e a cosa legarlo; il Codex ne legge attacco e coda. | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |
| F29 | Carte sonore | Musica · Audio registrati | Abbinano un effetto a un tipo, una scheda, un'area o un evento. Vince la più precisa: gioco, campagna, tipo, area, scheda, Mano. Garanzie: Raggio in metri (base 6 m), volume, sfumatura. | Effetti. (da F25) | Carte su entità e aree. (a F32) | Utente + Codex: Le carte arrivano già dal tipo; tu disegni aree o fai «Solo questa scheda». | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |
| F30 | Clima della scena | Direzione · Orchestra | I tag mood delle entità in scena votano un clima a 3 assi; pesano grado della matrioska e vicinanza (0 a 30 m). Garanzie: Solo gli stati votano; gli impulsi vanno agli effetti. | Stato della scena: luogo, PNG, nodo, scontro, meteo, ora. (da —) | Clima corrente. (a F31) | Codex: Automatico dai tag; «Compila con l'IA» può proporre le parole mood, che tu approvi. | da fare (demo approvata) | Direttore: nessuno (in attesa della decisione D1) |
| F31 | Direttore col gusto | Direzione · Partiture | Sceglie la partitura dal clima e cambia con calma: intensità a ogni battuta, strumenti a fine frase, partitura a fine sezione con un ponte. Carattere a 4 manopole. Modello approvato da Nico il 15/12. Garanzie: Cambi solo sul battere; battito comunicato ai dispositivi (DO10). | Clima, archivio partiture, momenti clou. (da F23, F30, F28) | Note da suonare, battuta per battuta, e registro col perché. (a F33) | Codex: Automatico, col carattere che scegli tu nelle impostazioni. | da fare (demo approvata) | Direttore: nessuno (in attesa della decisione D1) |
| F32 | Regia degli effetti | Direzione · Audio registrati | Ascolta gli eventi (passo, colpo, porta, nodo scattato) e fa suonare le carte giuste nel punto giusto. Garanzie: Gli eventi portano solo codici; un errore non ferma gli altri. | Eventi del programma e carte sonore. (da F29) | Suoni puntuali e ambienti in ciclo. (a F34) | Codex: Automatico dagli eventi. | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |
| F33 | Orchestra che suona | Tavolo · Orchestra | Per ogni nota del direttore chiede alla libreria «strumento, nota, forza, articolazione» e la suona. Garanzie: Risposta immediata dall'indice; carica solo gli strumenti accesi. | Note del direttore, capacità. (da F22, F31) | Il letto musicale. (a F34) | Codex: Automatico. | da fare | Direttore: nessuno (in attesa della decisione D1) |
| F34 | Mixer a 4 strati | Tavolo · Partiture | Il momento abbassa gli altri strati, il puntuale scavalca l'ambiente; tutto sfumato. Garanzie: Volumi coerenti perché tarati a monte. | Letto, ambienti, puntuali, momenti. (da F33, F32, F28, F35) | Quello che si sente, su PC e TV. (a —) | Codex: Automatico. | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |
| F35 | Mano del master | Tavolo · Audio registrati | Il master vede «Si sente adesso» e può tutto: zittire, alzare, tenere un suono (solo ora, fino a fine scena, per sempre su quella scheda) e tornare al programma sfumando. Garanzie: I ritocchi vanno nel registro con Annulla. | Ritocchi del master. (da —) | Ritocco veloce o variazione permanente. (a F34) | Utente: Solo tu, al Tavolo, quando vuoi. | da fare (demo approvata) | Regia del suono: nessuno (in attesa della decisione D1) |

## Cosa la libreria deve garantire al Tavolo

Ogni requisito nasce da un bisogno del Tavolo (tra parentesi i passi che ne hanno bisogno).

1. **Risposta immediata.** Per ogni nota il direttore chiede «strumento, nota, forza, articolazione»: la risposta arriva da un indice a codici fissi, senza ricerche. (F33, F18)
2. **Passaggi fra le note.** Legato, staccato, glissato sono capacità dello strumento con i loro tempi, non trucchi del direttore. (F18, F31)
3. **Ruoli ed estensione.** Ogni strumento dice quali ruoli sa fare (melodia, basso, tappeto…) e dove arriva, così il direttore sceglie senza provare. (F22, F31)
4. **Peso dichiarato.** Si caricano solo gli strumenti accesi nella scena; ognuno dice quanto pesa in memoria. (F22, F33)
5. **Ogni rigo ha il suo strumento.** Il nome di ogni parte corrisponde a uno strumento della libreria, oppure a una riassegnazione scritta. (F19, F23)
6. **Dati del direttore completi.** Tonalità, tempo, metro, sezioni con cadenze, ruoli con soglia di tensione: senza, il direttore non sa dove cambiare. (F19, F31)
7. **Zona di clima.** Ogni partitura dice in quale clima sta, con le parole mood della lista chiusa. (F23, F30)
8. **Effetti puliti e pari.** Volume uniforme, cicli senza click, silenzi tagliati. (F10, F25)
9. **Raggio e tag.** Ogni effetto ha la distanza in metri e i tag della lista chiusa, così la regia lo piazza da sola. (F29, F32)
10. **Licenza e credito.** Ogni file porta fonte, licenza e credito; le registrazioni di sola misura non entrano mai. (F2, F1)
11. **Tag di stile.** I due tag di stile (pezzo e resa) permettono a ogni campagna di accendere o spegnere un asset. (F22, F25)
12. **In revisione ma usabile.** Un asset nuovo si usa subito, con il segno «in revisione» visibile dove suona. (F17, F21)
