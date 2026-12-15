# Pezzi ripresi dal Codex di prima

| Pezzo | Da dove | Stato |
|---|---|---|
| Glifo a bolle (fuoco al centro, legami colorati con filtri, bolle elastiche) | client/src/nuovo/Glifo.tsx + condiviso/glifo.ts, lavoro del 13/12 | da portare |
| Editor dell'Atlante | banco pc2, client/src/nuovo/EditorAtlante.tsx | da portare |
| Lezione sulle chiavi (cassaforte e centralino, 15/12/2026) | Codex di prima: chiavi nei segreti dell'ambiente e mai nel repo; Freesound già usato per la libreria audio | ripresa solo la lezione, nessun codice: cassaforte cifrata e centralino scritti da zero (R7) |
| Lezione sui file di campagna (database, 15/12/2026) | Codex di prima: un file SQLite .codex per mondo, migrazioni numerate | ripresa solo la lezione; database, anagrafe e indice scritti da zero (R7), con SQLite di Node invece di una libreria esterna |
| Nucleo dei motori (15/12/2026) | server/mondo/nucleo.ts, condiviso/nucleo.ts (PR 475, 478) | ripreso: matrioska, profili, due ritocchi. Cambiato: tabelle invece dell'info JSON, scadenze iscritte dai motori invece di leggere scena/sessione, registro con Annulla del nucleo, memoria per motore. Lasciato: le «impostazioni vecchie» (in NG non ce ne sono) |
| Tunnel del tavolo (15/12/2026) | server/giocatori/tavolo.ts (Tailscale Funnel) | ripreso: porte 443/8443/10000, porte già usate, link di permesso. Cambiato: passa dal centralino, porta solo alla porta dei giocatori, si apre e chiude con la sessione. Lasciato: casella online, certificato di casa, profilo di rete di Windows |
| Situazione (15/12/2026) | condiviso/situazione.ts | ripreso: assi di base, parole a matrioska, intensità 0-100. Cambiato: vocabolario in tabella della campagna, eredità lungo le entità, forzature con scadenze del nucleo, registro con Annulla. Lasciato per ora: regola di scelta delle versioni delle voci (arriva col pool), disordine |
| Motore del tempo (15/12/2026) | server/mondo/tempo.ts, condiviso/tempo.ts (PR 482) | ripreso: porta unica con prova, registro con Riporta, ganci, profili delle conferme, durata in parole. Cambiato: orologi per PG invece dell'info «oggi/ora», calendario e fasce nelle regole del motore. Lasciato: Rimanda e feste (arrivano con eventi e calendario del pacchetto) |
| Trame a colori (15/12/2026) | libreria trame, inventario del riordino 11/12 | ripreso: 22 miniature a colori delle assi di legno e i loro dati, solo per la simulazione di «Importa asset» (`client/src/simulazioni/superfici/`). Cambiato: entrano dalla filiera con assi, tag, nome NG e codice fisso. Lasciato: le versioni in bianco e nero |

I pezzi ancora da riprendere sono anche nell'album dei francobolli (`server/francobolli/elenco.json`): quando un pezzo entra davvero nel New Gen, va scritto qui e il suo francobollo si può togliere.
