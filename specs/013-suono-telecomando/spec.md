# Specifica: il suono nel telecomando (schermata Musica della pulsantiera)

**Da**: Nico, 17/12/2026 11:31 (thread «Disegnare le interfacce del suono in NG»): «iniziamo sviluppando l'ambiente
suono nel telecomando, poi le pagine principali legate al suono». **Demo**: https://claude.ai/artifact/FqShYrUx29iTuWekHe3cnt
(luogo 13 «Telecomando · barra di stato e pulsantiera Musica»). **Stato**: pagina con simulazioni (passo 6).
Distretto Suono, passi F34 (mixer) e F35 (Mano del master) del flusso.

## Cosa fa
- Dalla **barra di stato** l'icona Musica apre la sua schermata nella pulsantiera; l'icona **pulsa** quando un momento
  clou aspetta il master e diventa **rossa** col silenzio di scena.
- **Suona adesso**: lo spartito dell'orchestra, il brano del momento o il silenzio, con l'origine: dal programma
  (automatico) o ✋ Mano.
- **Umore e tensione** a passi di 10: ogni passo è un ritocco della Mano, che dura **fino a fine scena** di base.
  Durata: solo ora · fine scena · **tienilo** (il ritocco diventa il programma). **↺ Programma** torna all'automatico.
- **Momento pronto**: a fine frase · subito · non ora; mentre suona, **Rientra**.
- **Strati** orchestra, effetti, momenti (0-100) e **silenzio di scena**.
- **Apri Suono ›** porta alla pagina Suono dell'Officina.
- **Regola di Nico (17/12 11:35)**: al Tavolo il telecomando imposta **variazioni sullo schema preimpostato** (tutto
  quanto sopra); in Officina porta **tool rapidi**: la linguetta diventa «Suono · tool rapidi» sull'entità in fuoco:
  abbina un effetto (solo questa o tutto il tipo; sempre, a un evento, a intervalli), mood (≤ 2 parole + colore),
  prova d'ascolto (ora, meteo, pericolo), «Non va»; ultimi gesti con ↶. Leitmotiv: decisione ancora aperta, fuori.

## Azioni (simulate, `client/src/simulazioni/suono-adesso.ts`)
`suono.adesso.leggi`, `suono.adesso.clima {umore?, tensione?}`, `suono.adesso.mano {durata}`, `suono.adesso.ritorna`,
`suono.adesso.silenzio {acceso}`, `suono.adesso.momento {scelta}`, `suono.adesso.strato {strato, livello}`;
Officina: `suono.rapido.leggi`, `suono.rapido.abbina`, `suono.rapido.mood`, `suono.rapido.prova`, `suono.rapido.nonva`, `suono.rapido.annulla`.
Forme provvisorie (CA11): `moduli/suono/forme/adesso.ts`.

## Fuori da qui
Il direttore vero che segue il clima (F31), la regia che scade la Mano a fine scena (F35), l'audio vero, Meteo e
Calendario della pulsantiera.
