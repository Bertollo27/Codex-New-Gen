# Specifica 009: pelle e vestito dal riconoscitore, pezzi del cantiere

**Da**: Nico, 20/12/2026 15:39 (riconoscitore a zone, programma residente PRG-0009), 16:33 («un passaggio automatico
che metta le basi, poi i tool per rifinire»), 20:29 (i pezzi senza etichette imposte: «Pezzo N», da taggare);
21/12 00:56 («procedi con tutto, regole di miglioramento»).

## Cosa entra

1. **Quando**: all'apertura di un modello che non ha ancora la voce «zone» (Pelle e vestito) nel fascicolo, da solo,
   senza cancelli (come nel cantiere). Nella fase Colore, sotto «Zone», una riga dice a che punto è; «↻ Riprova» se il
   riconoscitore non risponde.
2. **Foto** (officina, solo la prima volta): 8 angoli attorno (0, 45 … 315°), 1024 px, fondo bianco, margine 0,8, la
   foto a colori (PNG) e la stessa vista «a numeri di faccia» (uint32 per pixel: 0 fondo, i+1 = triangolo i
   nell'ordine comune dei triangoli). Più `facce.bin` (3 punti saldati per triangolo, per le isole del riconoscitore).
3. **Dove**: nel fascicolo del modello, `riconoscitore/_zone/<codice>/` (col_<angolo>.png, id_<angolo>.bin, facce.bin,
   info.json scritto per ultimo, con `banco` = dove rispondere). Il riconoscitore risponde in
   `riconoscitore/<codice>.banco.json` (voce «zone», formato zone/1 di PRG-0009).
4. **Il lavoro si chiede** al riconoscitore (`POST /lavoro`, 127.0.0.1:4520; `BANCO_RICONOSCITORE` per le prove). Se
   non risponde: BD-0018 («è acceso?»), le foto restano per il «Riprova». La pagina ripassa ogni 10 s, al massimo
   15 minuti.
5. **La risposta si controlla** (BD-0019 se no): formato zone/1, programma, impronta, un'etichetta 0-3 per ogni
   triangolo del modello. Entra nel fascicolo come voce «zone», versione `ric-<versione del riconoscitore>`.
6. **Zone del Colore**, una volta sola per lavoro: i triangoli che nessuna foto ha visto prendono l'etichetta dei
   vicini (12 giri, poi 3 giri di maggioranza contro i puntini, come il cantiere); «Pelle (riconoscitore)» pelle,
   «Vestito (riconoscitore)» tessuto, «Da decidere (riconoscitore)» altro («non so» resta a sé). Le vuote non entrano.
7. **Pezzi del cantiere** (voce «pezzi», pezzi/1, arrivata col .banco.json): «Pezzo N», materiale «da taggare», i non
   visti coi vicini (30 giri).
8. **Miglioramento rispetto al cantiere**: il cantiere ricordava le zone automatiche nella memoria del browser e le
   rimetteva se Nico le toglieva; qui le zone del Colore ricordano gli automatismi già messi (`applicate`, nel fascicolo):
   anche tolte o unite ad altre, non tornano. Foto e risposta stanno nel fascicolo, non in una cartella sul desktop.

## Fatto quando

- Prove pure: riempimento dei non visti, zone di pelle e vestito, pezzi; foto controllate e scritte con info.json per
  ultimo; giro completo con un riconoscitore finto (foto una volta, lavoro chiesto, voce salvata, poi basta); risposta
  per un altro modello (BD-0019); riconoscitore spento (BD-0018) e poi riacceso; `applicate` nel fascicolo.
- Prova nella finestra (`prove/riconoscitore-finestra.cjs`) con un riconoscitore finto che controlla le foto (numeri
  di faccia entro i triangoli, il fondo bianco della foto a colori esattamente dove non c'è nessun triangolo) e mette
  pelle sopra la metà della foto di fronte: le zone tornano al posto giusto sul modello e non si rimettono riaprendo.

## Fuori (per ora)

- Le viste mirate dalla bambola (mani, viso) che il riconoscitore sa usare: arrivano con la bambola (pezzo 5).
- Il lavoro «pezzi» non c'è nel riconoscitore: i pezzi arrivano solo dal cantiere.
