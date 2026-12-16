# Tool a bolle e Bacheche

> Quando leggerla: quando si tocca Mappa, Glifo o le Bacheche di Tavolo e Officina.

Tool a bolle (14/12/2026, demo approvata da Nico): Tavolo › Mappa e Tavolo › Glifo mostrano le stesse bolle con gli stessi petali; il fuoco è uno solo (`fuoco.*`) e Tab passa dall'una all'altra tenendolo. La scena (`client/src/bolle/scena.ts`) disegna e fa muovere; mondo, ricetta dei petali e stato delle voci sono nella simulazione `bolle.*`. Il mondo è neutro, generato nella simulazione (niente esempi né asset dal Codex di prima, Nico 14/12/2026).

Bacheca del Tavolo (14/12/2026, demo approvata da Nico): segue il fuoco e tiene pronta la sua scheda senza aprirla; la scheda intera si apre sopra (doppio clic su bolla, petalo o voce in Mappa e Glifo) con tutte le foglie, anche quelle che adesso non sono petali. Registro a fasce Tenute · Adesso · Di recente · Dormienti (a mazzetti) · Uscite, riordinato da una regola unica con profili di pulizia; non si riordina mentre la guardi e ogni mossa automatica si annulla. Tab: Mappa → Glifo → Bacheca → Mappa. Tempo e scena sono di prova (⏩, Cambia scena, Fine sessione) finché non arrivano i motori veri.

Bacheca di Officina = preparazione (14/12/2026, demo approvata da Nico): la scaletta della prossima sessione in quattro gruppi (Apertura: dove sono i PG e chi c'è; Probabili: le quest accese, i loro legati e le tappe; In arrivo: gli eventi del calendario, vuoto finché non c'è il motore del tempo; Di riserva: le aggiunte del master). Ogni carta mostra le sezioni ancora vuote («manca»): toccandole la scheda si apre lì. In Officina la scheda non entra nel registro e la pulizia è ferma. «▶ Porta al tavolo» precarica la Bacheca del Tavolo (Probabili tenute, Apertura in Adesso), annullabile.
