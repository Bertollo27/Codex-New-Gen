# Specifica 006: pattern della texture

**Da**: Nico, 20/12/2026 04:27-04:33 (cantiere: «il programma cerca da solo i pattern, io correggo»), 05:06 (pattern
nella catena automatica all'apertura), 06:08 (una famiglia alla volta: «▶ Prendi la prossima»); 21/12 00:56.

## Cosa entra

1. **Firma** di ogni punto dalla texture (letta a 1024 px al massimo): colore medio Lab, contrasto, variazione di
   colore e fittezza del dettaglio in un quadratino attorno alla sua UV; poi stesa sui vicini (8 giri).
2. **Famiglie**: k-medie (3-16, base 8) con seme fisso (stesso modello, stesse famiglie); la luminosità pesa poco (è
   la luce dipinta); 6 giri di maggioranza fra vicini. Nome proposto dal tipo (liscio, venato, decorato) e materiale
   proposto dal colore medio. Si calcolano da sole la prima volta che si apre il modello nella fase Colore.
3. **Correzioni**: nome e materiale di ogni famiglia; «⤵ Unisci le segnate»; «✂» divide una famiglia con due clic
   sul modello (ogni punto va con l'esempio più simile; due esempi troppo simili non dividono e il programma lo dice).
4. **Nelle zone**: «▶» su una famiglia o «▶ Prendi la prossima» (la più grande che resta) la mette nella scelta
   azzurra con nome e materiale proposti; la si ritocca con gli strumenti del colore e «✓ Registra»: i suoi punti
   escono dalle famiglie. «✓ Tutte in zone» registra insieme le famiglie che restano.
5. **Salvataggio**: da solo, voce `famiglie` (formato `pattern-banco/1`: centri, normalizzazione, nomi, materiali e un
   byte per triangolo, 255 = già in una zona). La voce `pattern` resta quella del cantiere (formato suo, entra ed
   esce col `.banco.json`).

## Fatto quando

- Prove su un'immagine nota (metà liscia, metà a righe): famiglie giuste e stabili, unisci, dividi, andata e ritorno
  triangoli ↔ punti, salvataggio ed errori.
- Prova nella finestra su Aurencast (`prove/pattern-finestra.cjs`): famiglie da sole all'apertura, prendi la
  prossima, registra, dividi, riapertura.
