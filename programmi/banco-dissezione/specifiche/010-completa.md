# Specifica 010: 🧠 Completa col riconoscitore

**Da**: Nico, 20/12/2026 20:51 (cantiere: «qui sta la chiave»: il pattern è preciso ma stretto, il riconoscitore capisce
l'oggetto intero), 21/12 00:10 («come si attiva?»: pulsante sulla scelta azzurra), 00:56 («procedi con tutto, regole
di miglioramento»).

## Cosa entra

1. **Dove**: fase «0 · Colore», riga della scelta, pulsante «🧠 Completa». Il campione è la scelta azzurra (i triangoli
   con almeno 2 punti scelti). Servono le famiglie dei pattern: se mancano, lo dice.
2. **Lavoro** (completa/1 del riconoscitore PRG-0009): nel fascicolo, `riconoscitore/_completa/<codice>-<ms>/`,
   `campione.bin` (un byte per triangolo) e info.json per ultimo, con `foto: _zone/<codice>`. Le foto sono quelle di
   pelle e vestito; se mancano, si fanno prima. Si chiede con `POST /lavoro` (BD-0018 se il riconoscitore è spento).
3. **Esito**: la pagina ripassa ogni 5 s per al massimo 5 minuti. Il programma legge `fatto.json` (BD-0020 se dice
   `errore`) e `copertura.bin` (BD-0019 se è di un'altra lunghezza o ha valori fuori da 0-100 e 255).
4. **Isole**: triangoli della stessa famiglia di pattern che si toccano (un punto saldato in comune); i triangoli già
   in una zona (FATTA) non contano. Entra ogni isola coperta in media almeno al 60% (sui triangoli visti), che non sia
   già per metà nella scelta. Si sommano alla scelta azzurra col passo (soglia, isole, triangoli, lavoro); si ritocca
   e si registra come ogni scelta.
5. **Miglioramento rispetto al cantiere**: le isole si fanno su tutta la superficie saldata (nel cantiere maglia per
   maglia, con un giro per famiglia); il lavoro sta nel fascicolo e il nome del lavoro si controlla prima di leggere
   (niente percorsi da fuori); errore del riconoscitore e risposta sbagliata hanno i loro codici.

## Fatto quando

- Prove pure: isole (stessa famiglia staccata = un'altra isola, FATTA fuori); isole coperte (entra la famiglia al 70%,
  non quella al 40%, non la mai vista, non quella già nella scelta; soglia più alta = niente).
- Prove col riconoscitore finto: lavoro e info.json giusti, foto non rifatte, esito che aspetta, BD-0019, BD-0020,
  campione vuoto o di un'altra lunghezza, nome del lavoro da fuori.
- Prova nella finestra (`prove/completa-finestra.cjs`) sull'orco: la famiglia più grande come campione, le isole
  coperte entrano nella scelta.
