# Piano: Telefoni al tavolo senza riabbinamenti

**Cartella**: `specs/004-telefoni-al-tavolo` | **Data**: 15/12/2026 | **Specifica**: [spec.md](spec.md)

## Contesto tecnico
- TypeScript su Node, solo libreria standard (http, crypto, net/tls, child_process): nessuna dipendenza nuova.
- Ripreso dal Codex di prima `server/giocatori/tavolo.ts` (Tailscale Funnel: porte 443/8443/10000, link di permesso, porte già usate da altri), ripulito: niente casella online, niente certificato di casa, il tunnel porta solo alla porta dei giocatori.
- Migrazione `003-partecipanti.sql` nel database della campagna (stato di gioco).

## Controllo della costituzione
- II. Approvato da Nico (15/12/2026).
- III. Il server decide: gettone → dispositivo → profilo → legame → PG; la pagina non decide niente.
- IV. Niente righe superflue: niente servizio online, niente amicizie o campagne pubbliche (vision).
- A34. Tunnel e posta passano dal centralino e dal suo registro; la password della posta sta in cassaforte.
- C11. Porta dei giocatori separata, una coda per dispositivo.

## Struttura
```
server/db/migrazioni/003-partecipanti.sql  gioco_partecipanti (profilo → PG, PG unico)
server/accoglienza/rubrica.ts              profili (parola scrypt), dispositivi (gettone sha256, conferma), inviti, scelta del tunnel
server/accoglienza/partecipanti.ts         lega, slega, PG di un profilo
server/accoglienza/porta.ts                porta dei giocatori (4501), azioni giocatore.*, code per dispositivo, avvia/termina, mail
server/centralino/tunnel.ts                Tailscale Funnel dal centralino
server/centralino/smtp.ts                  client SMTP minimo (TLS 465 o STARTTLS 587)
server/centralino/servizi.ts               servizio «Posta del master» sulla spina posta
server/azioni/accoglienza.ts               sessione.stato|avvia|termina, accoglienza.*
test/accoglienza.test.ts
```
