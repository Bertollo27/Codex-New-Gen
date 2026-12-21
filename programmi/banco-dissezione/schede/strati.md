# Scheda: strati e gusci

**Cosa fa.** Dice per ogni punto del modello quanto sta fuori dal corpo (la bambola montata) e divide il modello in gusci
per strato e zona, da sbucciare nella fase «2 · Strati». Specifica 016.

**Come è fatto.** `src/strati/strati.ts` (funzioni pure: `misuraStrati`, `calcolaGusci`), `src/strati/forme.ts` (testo
del fascicolo), `src/strati/salva-strati.ts` (Node: azioni `banco.strati`, `banco.gusci`), `src/pagina/strati.ts`.

**Dati.** Voci «strati» (`strati-banco/1`) e «gusci» (`gusci-banco/1`), versione 1, dietro «✓ Approva il manichino».

**Misure (21/12, orco nel container, 23 mila triangoli).** Strati e gusci 0,4 s dopo l'approvazione; 5 strati, 17 gusci.

**Prove.** `test/strati.test.ts` (3) e `prove/strati-finestra.cjs`.
