# Specifica: Analizzatore audio (passo 2 della filiera)

**Da**: Nico, 15/12/2026 (RV8 approvata; gli effetti sonori passano da «Importa asset»). **Stato**: nel back, unito.

## Cosa fa
`analizzaAudio(file, { ciclo? })` in `server/librerie/analisi-audio.ts` legge un file audio (mp3, ogg, wav, flac…) con
ffmpeg, chiamato dal centralino (A34, `server/centralino/ffmpeg.ts`), e dà `AnalisiAudio`:
- durata, campionamento, canali;
- volume integrato in LUFS (EBU R128) e picco vero in dBTP;
- silenzi all'inizio e alla fine (sotto -60 dB);
- campioni tagliati al massimo (clipping);
- con `ciclo`, il salto fra l'ultimo e il primo campione (il click del ciclo), in dB;
- le righe con l'esito (ok, dubbio, no) e l'esito peggiore, pronte per la filiera.

## Soglie (`SOGLIE`, si cambiano in un punto solo)
Volume fra -24 e -12 LUFS (fuori = dubbio, Correggi porta a -18) · picco sopra -1 dBTP = dubbio · clipping = no ·
silenzio ai bordi oltre 0,3 s = dubbio · durata sotto 0,05 s = no · salto del ciclo sopra -30 dB = dubbio, sopra -12 dB = no.

## Fuori da qui
Intonazione e rumore di fondo (si aggiungono quando servono agli strumenti), la correzione automatica (Correggi).
Se ffmpeg manca sul PC, l'errore lo dice.
