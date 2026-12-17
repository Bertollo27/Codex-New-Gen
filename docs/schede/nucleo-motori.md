# Nucleo comune dei motori

> Quando leggerla: quando si scrive o si iscrive un motore.

Nucleo comune dei motori (Nico 15/12/2026, `specs/003-nucleo-motori/`): ogni motore si iscrive (`registraMotore` in `server/nucleo/motori.ts`) con il suo albero di regole e i profili predefiniti. Catena del valore: base → profili scelti a ogni blocco della matrioska → ritocchi della campagna → ritocco PERMANENTE della scheda (contenuto) → ritocchi VELOCI del tavolo (stato di gioco, scadono da soli). Le scadenze (scena, sessione, giorno) le iscrivono i motori che le conoscono con `registraScadenza`; «mano» c'è sempre. Ogni cambio va nel registro con Annulla (`mondo_registro`), che non passa sopra cambi più recenti; ogni riga ricorda la schermata da cui è partita e Maiusc+⌫ annulla l'ultima (`motore.annulla.ultima`, [Indietro e Annulla](indietro-annulla.md)). I motori leggono con `regola(db, motore, percorso, voce?)` da una memoria rifatta solo quando quel motore cambia. Parte pura in `server/nucleo/matrioska.ts`. Azioni `motore.*`. Primo motore vero iscritto: il tempo. Prove: `test/nucleo.test.ts`.

I motori nati nel capannone (`moduli/capannone/`, Nico 17/12/2026) si iscrivono dalla porta: `registraMotore` è esportata da `server/porta.ts`.
