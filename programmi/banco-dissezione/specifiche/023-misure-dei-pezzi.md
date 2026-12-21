# Specifica 023: misure dei pezzi rispetto alla base 0 (pezzi-misure/1)

**Da**: Nico, 21/12/2026 19:00 («parametrare i singoli pezzi rispetto il modello generico di riferimento e codificarne
le regole… il nostro sistema sa cosa vuole dire possente, e lo differenzia anche per i vari muscoli»). Formato concordato
col thread «Creare la base 0 e gli archetipi dei corpi» (che scrive le regole come `regole-stile/1`).

## Cosa entra

1. **Ossi di misura** (`src/misure/misure.ts`): busto (fra le anche → fra le spalle), collo e testa (→ cima), e per lato
   braccio, avambraccio, coscia, gamba, piede, dai punti dello scheletro del Banco. Telaio: asse lungo l'osso, «avanti»
   = sinistra × su della figura (X sinistra, Y su, Z avanti come la base 0).
2. **Misura**: ogni punto va all'osso più vicino; 8 fette lungo l'osso × 8 direzioni attorno; raggio = 90° percentile
   della distanza dall'asse, diviso per la lunghezza dell'osso (modelli di grandezza diversa si confrontano).
3. **Corpi di riferimento**: `corpi/misure-base0.json` (8 archetipi reali della base 0: normale, secco, grasso, possente,
   uomo e donna), fatto con la stessa funzione da `prove/misure-base0.mts` coi punti di `alias_banco` (punti-legati.json).
   La pelle del modello (materiale pelle o gruppo Corpo) sceglie il più vicino (media di |log rapporto|).
4. **pezzi-misure/1** (voce «misure», dopo «colore»): per ogni pezzo nome, materiale, gruppo, corpo, tag, triangoli,
   baricentro, misure per osso, rapporti col corpo di riferimento; i pezzi non di pelle anche lo spessore sopra la pelle
   in mm, fetta per fetta. Si calcola e si salva con il modello a livelli (divisione finita o «🗂 Salva a livelli»).

## Fatto quando

- Prove (`test/misure.test.ts`): telaio giusto; su un braccio a tubo raggi = r/L, rapporto 1 col corpo giusto, bracciale
  spesso 10 mm sopra la pelle; gli 8 corpi della base 0 si riconoscono fra loro; misure sbagliate fermate; voce salvata.
- Lo stile possente della base 0 (non fra i riferimenti) risulta più vicino a «possente uomo», avambraccio +10%.

## Poi

- Aggancio dei pezzi agli indici dei vertici della base 0 liv2 (chiesto dal thread base 0): serve la base 0 messa in posa
  sullo scheletro del modello.
- Misure per gruppo muscolare (20 gruppi della base 0) e regole dai modelli coerenti di uno stile.
