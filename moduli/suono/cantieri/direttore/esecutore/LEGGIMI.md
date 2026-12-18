# Esecutore dal vivo (cantiere Direttore, passo F33 «l'orchestra che suona»)

Suona gli strumenti della libreria «Campioni degli strumenti» (SFZ + indice .json + FLAC 44,1 kHz, esportati
dall'accordatore) mentre la musica viene decisa: ogni nota diventa un **piano** (pezzi di campione, velocità, volume)
e il piano lo suona Web Audio. Thread «Suonare dal vivo la libreria musicale» (Nico 17/12/2026: improvvisare dal vivo
sul mood scelto, tutto dentro NG).

| File | Cosa fa |
|---|---|
| `sfz.ts` | legge l'SFZ della libreria e i tipi dell'indice |
| `resa.ts` | regole della resa R1-R8 (forza, intonazione fine e dell'attacco, tenuta in ciclo e coda vera, legato, staccato, strumenti che si spengono, colpi, livello) |
| `ciclo.ts` | il ciclo della tenuta cucito senza clic |
| `musicisti.ts` | regole dell'esecuzione E1-E3 (posto nel tempo, scarti degli attacchi, posto nello spazio) |
| `strumento.ts` | uno strumento pronto: SFZ + indice + campioni preparati |
| `fuori-linea.ts` | stesso piano reso fuori linea: prove e confronti |
| `legature.ts` | le note legate che si toccano entrano legate (R4) e 30 ms prima, anche a cavallo delle battute |
| `web.ts` | l'orchestra in Web Audio: passa-alto 30 Hz, una sola sala, limitatore che non taglia l'onda |

## Lezioni (dal ronzio del 17/12/2026)
- Il ronzio nel tutti erano **battimenti**: strumenti scordati fra loro di 10-60 cent sulla stessa nota. L'intonazione
  fine per campione (tune) è obbligatoria; le note corte usano l'intonazione dell'attacco, che spesso parte calante.
- Due strumenti all'unisono non devono attaccare nello stesso campione (E2), e la sala è una sola sul totale.
- Misura del ronzio e dell'intonazione: script `ruvidezza.py` e `deriva.py` (fuori dal repository, cartella del
  progetto `partiture-medievali/suonare-dal-vivo/` e `passaggio-suonare-dal-vivo/misure/`).

## Lezioni (dalle micropause del 18/12/2026)
- Le note legate vanno scritte per tutto il loro valore: il 5% tolto lasciava un filo di silenzio a ogni battuta, che
  sulle note tenute si sente come una micropausa. Le note legate che si toccano entrano legate e 30 ms prima.
- Uno strumento nuovo non deve perdere le prime note: la pagina carica prima gli strumenti del brano in corso e del
  mood chiesto (`daCaricare`), il concerto aspetta finché ha margine, e conta i buchi (riga «Buchi nell'esecuzione»).
- Prova fuori linea (16 battute, libreria vera, cali improvvisi > 6 dB): solenne 18 → 5, sereno 58 → 19, cupo 41 → 20.

## Collaudo fatto
«Verso la breccia» (20 strumenti) reso con questo esecutore dalla libreria vera: violino, flauto e contrabbasso entro
2 cent di mediana; ruvidezza media 0,55 contro 0,61 del motore della libreria.

## Da fare
- Attacco copiato dalla nota vera (segui_attacco della libreria) e livello sul corpo della nota.
- Collegamento alla pagina Orchestra: il server serve la cartella della libreria, la pagina carica gli strumenti.
- Improvvisatore (cantiere Compositore) e direttore sul mood.
