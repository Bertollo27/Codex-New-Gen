# Scheda delle variabili (Situazione)

> Quando leggerla: quando si toccano assi, parole di stato o forzature.

Scheda delle variabili (Nico 15/12/2026, regole V3-V4, `specs/006-scheda-variabili/`): vocabolario unico di assi e parole della campagna (`mondo_assi`, partenza = gli 8 assi della Situazione del Codex di prima, parole figlie con la madre, base per asse) e situazione di ogni entità (`server/nucleo/situazione.ts`): forzatura veloce del tavolo più vicina (`gioco_forzature`, scadenze del nucleo) → parola scritta più vicina lungo la matrioska delle entità (`mondo_situazione`) → base dell'asse; ogni valore con l'origine. Stagione e ora le darà il motore del tempo. Cambi nel registro del nucleo (`registraTabella`), con Annulla. Azioni `situazione.*`. Prove: `test/situazione.test.ts`.
