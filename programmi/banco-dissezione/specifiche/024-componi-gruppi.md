# Specifica 024: 🧩 Componi, gruppi di pezzi accesi e riapribili

**Da**: Nico, 21/12/2026 19:21 («se io mi trovo tutti i pezzi divisi poi fare le fusioni significa semplicemente
accendere un pezzo alla volta») e 19:23 («vedere il modello in un formato che evidenzi le divisioni dei pezzi; accendo
quelli che voglio, pennello per i ritocchi di fino e confermo la selezione creando un gruppo; a quel punto va solo
catalogato»).

## Cosa entra

1. **🧩 Componi** (Zone e pezzi): i pezzi non ancora in un gruppo si vedono a grigi alterni, quelli accesi coi loro colori;
   quelli già in un gruppo spariscono dalla vista (si vede subito cosa manca). Un clic su un pezzo lo accende, un altro
   lo spegne (con gli attrezzi a clic; col 🖌 Pennello si ritocca come sempre e ⤵ mette nel pezzo giusto).
2. **Fai gruppo**: i pezzi accesi diventano un gruppo col nome scritto. I pezzi restano (non è «⊕ Unisci», che li
   fonde): ↺ riapre il gruppo coi suoi pezzi accesi, ✕ lo scioglie. Un pezzo sta in un gruppo solo.
3. Si salvano nelle zone (zone-colore/1, campo facoltativo `insiemi: [{id, nome, pezzi}]`, controllato: pezzi che
   esistono, uno per gruppo). Un pezzo tolto esce dal suo gruppo; un gruppo vuoto sparisce.
4. **Modello a livelli**: i pezzi di un gruppo stanno sotto un nodo col nome del gruppo. **Misure**: ogni gruppo si
   misura anche intero («gruppo: <nome>»).

5. **Proposte sul gruppo** (lavoro gruppo/1 col riconoscitore, concordato col suo thread il 21/12): a «Fai gruppo» il
   Banco scrive `riconoscitore/_gruppo/<codice>-<ms>/` con gruppo.bin (un byte per triangolo) e per ultimo info.json, e
   chiede il lavoro; il riconoscitore fotografa solo il gruppo e risponde `<codice>.gruppo.json` (gruppo-proposta/1: i
   primi 3 tipi con la sicurezza, «non so», fino a 4 colori) e fatto.json. La pagina guarda ogni 10 s (30 minuti); le
   proposte diventano pulsanti «stivale 75%»: un clic sceglie il tipo (✓), che nessuna analisi tocca più. Riconoscitore
   spento: il lavoro aspetta; «🔍 Chiedi cos'è» lo richiede.

## Fatto quando

- Prove (`test/gruppo.test.ts`): lavoro gruppo/1 scritto bene, proposta controllata, errore del riconoscitore, riconoscitore
  spento che non blocca, gruppi vuoti o lunghi sbagliati fermati; i gruppi tengono lavoro, proposta e tipo.
- Prove pure (`test/proposta.test.ts`): gruppi tenuti, pezzi sconosciuti o in due gruppi fermati, nome obbligatorio.
- Nella finestra (`prove/componi-finestra.cjs`, orco): due pezzi accesi col clic, «Fai gruppo», il gruppo c'è dopo la
  riapertura del modello e ↺ lo riapre col suo nome; nessun errore.

## Poi

- Altre proposte sul gruppo intero (Nico 19:23), ognuna con lo stato calcolato / proposto / confermato e mai sopra
  quello confermato: categoria dal tipo, ossa e lato, gemello sx/dx, materiali, spessore e grandezza, rigido o morbido,
  contatti con gli altri gruppi, tag.
