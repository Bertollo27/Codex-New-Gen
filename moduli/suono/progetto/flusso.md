# Flusso del distretto Suono

Distretto del suono di NG (CA7-CA9, Nico 16/12/2026): era il cantiere «suono», ora coordina quattro cantieri
(accordatore, compositore e spartiti, direttore, regia del suono). Dal primo campione all'ultima nota al Tavolo. Questo
file è l'originale del flusso comune; pagina interattiva ricavata da qui (non lo sostituisce):
https://claude.ai/artifact/DQR7y7dqp3o5KKxxPYU9nn

Approvato da Nico «in linea di massima» il 16/12/2026. Passi nuovi, tolti o riordinati solo col suo sì. Ogni passo è
descritto in un posto solo: nel flusso del suo cantiere, oppure qui se è del core. Le frecce tratteggiate sono
ritorni: il ciclo misura-correggi (F13 → F12) e le partiture nuove del compositore (F27 → F23).

## Legenda: chi opera

| Chi opera | Quando | Segno |
|---|---|---|
| Utente | solo il master o il giocatore | forma tonda, ocra |
| Utente + Codex | l'utente sceglie, il Codex propone o esegue | rettangolo ocra bordato di scuro |
| Codex | automatico | rettangolo scuro |
| IA | l'IA collegata | esagono rosso mattone |

## Diagramma comune

I passi raggruppati per cantiere; le frecce fra un gruppo e l'altro sono le consegne fra cantieri, che passano dal distretto. I codici F sono unici in tutto il distretto e non cambiano se un passo passa a un altro cantiere.

```mermaid
flowchart TB
  subgraph C_accordatore["Cantiere Accordatore"]
    direction LR
    F1["F1 · Registrazioni di misura"]:::insieme
    F7["F7 · Taglio e scarto"]:::codex
    F11["F11 · Impronta"]:::codex
    F12["F12 · Accordatore"]:::codex
    F13["F13 · Misura e correggi"]:::codex
    F18["F18 · Capacità"]:::codex
  end
  subgraph C_compositore["Cantiere Compositore e spartiti"]
    direction LR
    F15{{"F15 · Porta in partitura"}}:::ia
    F26{{"F26 · Impronta di stile"}}:::ia
    F27{{"F27 · Compositore"}}:::ia
  end
  subgraph C_direttore["Cantiere Direttore"]
    direction LR
    F30["F30 · Clima della scena"]:::codex
    F31["F31 · Direttore col gusto"]:::codex
    F33["F33 · Orchestra che suona"]:::codex
  end
  subgraph C_regia["Cantiere Regia del suono"]
    direction LR
    F28(["F28 · Momenti clou"]):::utente
    F29["F29 · Carte sonore"]:::insieme
    F32["F32 · Regia degli effetti"]:::codex
    F34["F34 · Mixer a 4 strati"]:::codex
    F35(["F35 · Mano del master"]):::utente
  end
  subgraph K["Core (librerie)"]
    direction LR
    F2["F2 · Campioni liberi"]:::insieme
    F3["F3 · Spartiti liberi"]:::insieme
    F4["F4 · Brani registrati"]:::insieme
    F5["F5 · Effetti liberi"]:::insieme
    F6["F6 · Filiera dei campioni"]:::codex
    F8["F8 · Licenza brano per brano"]:::codex
    F9["F9 · Ingresso audio"]:::insieme
    F10["F10 · Analizzatore audio"]:::codex
    F14["F14 · MIDI in MusicXML"]:::codex
    F16["F16 · Correggi"]:::insieme
    F17(["F17 · Ascolto e voto"]):::utente
    F19["F19 · Partitura DO11"]:::insieme
    F20["F20 · Tag a faccette"]:::insieme
    F21(["F21 · Revisione a voti"]):::utente
    F22["F22 · Libreria Strumenti"]:::codex
    F23["F23 · Archivio Partiture"]:::codex
    F24["F24 · Libreria Brani"]:::codex
    F25["F25 · Libreria Effetti"]:::codex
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

## Dove sta ogni passo

| Codice | Passo | Dove sta |
|---|---|---|
| F1 | Registrazioni di misura | cantiere `accordatore` (`cantieri/accordatore/progetto/flusso.md`) |
| F2 | Campioni liberi | qui sotto (passo del core) |
| F3 | Spartiti liberi | qui sotto (passo del core) |
| F4 | Brani registrati | qui sotto (passo del core) |
| F5 | Effetti liberi | qui sotto (passo del core) |
| F6 | Filiera dei campioni | qui sotto (passo del core) |
| F7 | Taglio e scarto | cantiere `accordatore` (`cantieri/accordatore/progetto/flusso.md`) |
| F8 | Licenza brano per brano | qui sotto (passo del core) |
| F9 | Ingresso audio | qui sotto (passo del core) |
| F10 | Analizzatore audio | qui sotto (passo del core) |
| F11 | Impronta | cantiere `accordatore` (`cantieri/accordatore/progetto/flusso.md`) |
| F12 | Accordatore | cantiere `accordatore` (`cantieri/accordatore/progetto/flusso.md`) |
| F13 | Misura e correggi | cantiere `accordatore` (`cantieri/accordatore/progetto/flusso.md`) |
| F14 | MIDI in MusicXML | qui sotto (passo del core) |
| F15 | Porta in partitura | cantiere `compositore` (`cantieri/compositore/progetto/flusso.md`) |
| F16 | Correggi | qui sotto (passo del core) |
| F17 | Ascolto e voto | qui sotto (passo del core) |
| F18 | Capacità | cantiere `accordatore` (`cantieri/accordatore/progetto/flusso.md`) |
| F19 | Partitura DO11 | qui sotto (passo del core) |
| F20 | Tag a faccette | qui sotto (passo del core) |
| F21 | Revisione a voti | qui sotto (passo del core) |
| F22 | Libreria Strumenti | qui sotto (passo del core) |
| F23 | Archivio Partiture | qui sotto (passo del core) |
| F24 | Libreria Brani | qui sotto (passo del core) |
| F25 | Libreria Effetti | qui sotto (passo del core) |
| F26 | Impronta di stile | cantiere `compositore` (`cantieri/compositore/progetto/flusso.md`) |
| F27 | Compositore | cantiere `compositore` (`cantieri/compositore/progetto/flusso.md`) |
| F28 | Momenti clou | cantiere `regia` (`cantieri/regia/progetto/flusso.md`) |
| F29 | Carte sonore | cantiere `regia` (`cantieri/regia/progetto/flusso.md`) |
| F30 | Clima della scena | cantiere `direttore` (`cantieri/direttore/progetto/flusso.md`) |
| F31 | Direttore col gusto | cantiere `direttore` (`cantieri/direttore/progetto/flusso.md`) |
| F32 | Regia degli effetti | cantiere `regia` (`cantieri/regia/progetto/flusso.md`) |
| F33 | Orchestra che suona | cantiere `direttore` (`cantieri/direttore/progetto/flusso.md`) |
| F34 | Mixer a 4 strati | cantiere `regia` (`cantieri/regia/progetto/flusso.md`) |
| F35 | Mano del master | cantiere `regia` (`cantieri/regia/progetto/flusso.md`) |

## Passi comuni del distretto

Per ora nessun passo è comune a due cantieri senza stare nel core: l'analizzatore audio (F10) e la partitura DO11
(F19) sono già librerie del core. Un processo che serve a due cantieri sale qui (CA9).



## Passi del core

Stanno nel core (librerie, accoglienza, anagrafe): il distretto li usa e non li cambia; si cambiano solo con la procedura di `docs/core.md`.

| Codice | Passo | Fascia · corsia | Cosa fa | Riceve | Passa a | Chi opera | Stato | Parte (thread) |
|---|---|---|---|---|---|---|---|---|
| F2 | Campioni liberi | Fonti · Orchestra | Note singole registrate da fonti libere (CC0, pubblico dominio, CC BY con credito). Iowa: uso libero, credito all'Università dell'Iowa. Garanzie: Licenza ammessa (B12); Etherealwinds Harp è CC BY, non CC0. | Pacchetti scaricati dal centralino o dalla cartella delle librerie del pc2. (da —) | Campioni grezzi con fonte, licenza e credito. (a F6) | Utente + Codex: Tu cerchi e scegli; il Codex scarica, controlla la licenza e mette il codice. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F3 | Spartiti liberi | Fonti · Partiture | Partiture già scritte: MusicXML o MIDI. 1520 brani già archiviati sul pc2. Garanzie: The Session esclusa (vieta l'IA); PDMX va controllato brano per brano. | Ricerca dal programma, uguale a quella dei suoni. (da —) | Spartito grezzo con licenza brano per brano. (a F8) | Utente + Codex: Tu cerchi e scegli; il Codex scarica e ricontrolla la licenza. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F4 | Brani registrati | Fonti · Audio registrati | Musica registrata libera, per i momenti clou e come modello di stile. Garanzie: Solo licenze ammesse; CC BY con credito automatico. | Ricerca dal programma o cartella del Codex di prima. (da —) | Audio con licenza e credito. (a F9) | Utente + Codex: Tu cerchi e scegli; il Codex scarica. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F5 | Effetti liberi | Fonti · Audio registrati | Passi, porte, fuoco, folla, gabbiani: suoni brevi o sottofondi in ciclo. Garanzie: Chiave di Openverse sul pc2 da reinserire. | Ricerca dal programma (centralino) o file propri. (da —) | Audio con licenza e credito. (a F9) | Utente + Codex: Tu cerchi e scegli; il Codex scarica. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F6 | Filiera dei campioni | Accoglienza · Orchestra | Ogni campione viene misurato: altezza vera contro nota dichiarata, volume rispetto agli altri dello stesso strumento. Garanzie: Intonazione (YIN), volume contro la mediana; non si normalizza tutto a -18. | Campioni grezzi. (da F2) | Campioni con esito ok, dubbio o no. (a F7) | Codex: Tutto automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F8 | Licenza brano per brano | Accoglienza · Partiture | Ogni spartito ricontrolla la licenza alla fonte prima di scaricarlo. Garanzie: Licenza ammessa; formato riconosciuto. | Spartiti grezzi. (da F3) | MusicXML pronti, oppure MIDI da convertire. (a F14, F19) | Codex: Tutto automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F9 | Ingresso audio | Accoglienza · Audio registrati | Canale unico per tutti gli audio registrati. La filiera propone se è brano o effetto, il master conferma. Garanzie: La filiera automatica gira sempre; il master rivede sopra il suo esito. | Brani ed effetti scaricati. (da F4, F5) | Audio smistati: Tieni brano, Tieni effetto, Scarta. (a F10, F15) | Utente + Codex: Il Codex propone brano o effetto; tu confermi o scarti. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F10 | Analizzatore audio | Accoglienza · Audio registrati | Misure tecniche di ogni audio, con ffmpeg dal centralino. Garanzie: Volume fra -24 e -12 LUFS, picco sotto -1 dBTP, niente clipping, silenzi ai bordi sotto 0,3 s, click del ciclo sotto -30 dB. | Audio smistati. (da F9) | Righe ok, dubbio o no per ogni misura. (a F16) | Codex: Tutto automatico (ffmpeg). | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F14 | MIDI in MusicXML | Costruzione · Partiture | Gli spartiti MIDI (Mutopia, Commons) diventano partiture leggibili, un rigo per strumento. Garanzie: Le parti hanno il nome di uno strumento della libreria o una riassegnazione. | MIDI. (da F8) | MusicXML con part-name italiano. (a F19) | Codex: Tutto automatico. | da fare | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F16 | Correggi | Costruzione · Audio registrati | Corregge da solo quello che l'analizzatore segna: volume a -18 LUFS, silenzi tagliati, giunta del ciclo. Garanzie: Il prima resta salvato; il master sente il confronto. | Audio con esiti dubbi. (da F10) | Audio corretto, con il prima accanto per il confronto. (a F20) | Utente + Codex: Il Codex corregge; tu senti prima e dopo e tieni o scarti. | da fare | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F17 | Ascolto e voto | Catalogo · Orchestra | Lo strumento entra «in revisione» ed è usabile subito; dopo i voti viene promosso o bocciato. Garanzie: Il voto vale per la versione; il pareggio chiede un verdetto. | Strumento candidato. (da F13) | Strumento approvato, con la versione. (a F18) | Utente: Solo tu: ascolti e voti. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F19 | Partitura DO11 | Catalogo · Partiture | La forma comune di tutta la musica: un rigo per strumento con note, entrate, dinamiche, articolazioni, e accanto i dati per il direttore. Garanzie: Ogni parte corrisponde a uno strumento della libreria. | MusicXML (scaricati, convertiti o trascritti). (da F8, F14, F15) | Partitura con tonalità, modo, bpm, metro, sezioni con cadenze, ruoli con soglia di tensione, mood. (a F23) | Utente + Codex: Il Codex compila i dati del direttore; tu li ritocchi nell'editor a partitura. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F20 | Tag a faccette | Catalogo · Audio registrati | La filiera mette i tag da una lista chiusa, ognuno con la sua sicurezza; il master li spegne o ne aggiunge. Garanzie: Brani: tonalità e tempo obbligati. Effetti: categoria obbligata. | Audio analizzati. (da F16) | Tag confermati, tolti, aggiunti, scritti nel passo. (a F21) | Utente + Codex: Il Codex mette i tag con la sicurezza; tu li confermi, spegni o aggiungi. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F21 | Revisione a voti | Catalogo · Audio registrati | Come per gli strumenti: in revisione ma usabile, poi promosso o bocciato. Commenti su un punto in secondi o battute. Garanzie: Dieci voti, la maggioranza decide. | Audio con tag. (da F20) | Audio approvato. (a F24, F25) | Utente: Solo tu: voti e commenti. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F22 | Libreria Strumenti | Librerie · Orchestra | Strato esterno a tutte le campagne: ogni campagna accende gli strumenti con i due tag di stile (pezzo e resa). Garanzie: Codice fisso che non cambia se si rinomina o si sposta. | Strumenti approvati e le loro capacità. (da F18) | Strumenti pronti, con peso in memoria. (a F33) | Codex: Archivio automatico; tu accendi gli strumenti per campagna. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F23 | Archivio Partiture | Librerie · Partiture | Tutte le partiture, scaricate o composte, con il campo direttore. Garanzie: Suonabili con soli strumenti veri: oggi 0 di 1520, con riassegnazioni 913. | Partiture DO11. (da F19, F27) | Partiture cercabili per clima, ruoli, strumenti. (a F27, F31) | Codex: Archivio automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F24 | Libreria Brani | Librerie · Audio registrati | Brani registrati per i momenti clou. Garanzie: Mappa dei battiti accanto al brano. | Brani approvati. (da F21) | Brani con tonalità, tempo, attacco, climax, coda. (a F26, F28) | Codex: Archivio automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |
| F25 | Libreria Effetti | Librerie · Audio registrati | Effetti sonori per oggetti, luoghi, creature, gesti. Garanzie: Volume uniforme fra gli effetti. | Effetti approvati. (da F21) | Effetti con categoria, tag, cicli puliti. (a F29) | Codex: Archivio automatico. | fatto | Libreria del suono (core): «Progettare l'orchestra e l'editor del suono di NG» |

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
