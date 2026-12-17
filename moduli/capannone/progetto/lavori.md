# Lavori del capannone

## Cartellini dei motori

| Motore | Regole | Test | Funzionamento | Misura | Ottimizzazione | Core |
|---|---|---|---|---|---|---|
| Banco di prova (attrezzo) | decise 17/12 | superato | — | — | — | resta qui |
| Giornale dei fatti (bacheca) | decise (piano 17/12) | superato | superato (sonde verdi) | superato sul pc2, SSD (giorno 424 ms, mese 12,7 s) | superato (1° giro, PR 154) | attende il giro «tutto insieme» |
| Personaggi e relazioni | decise (domande 3, 4, 7 risposte da Nico il 13/12) | superato | superato (sonde verdi, 50 e 500 PNG) | pc2 rosso (giorno 746 ms, mese 22,4 s) | 1° giro: mese −31% nel container (6,6 s), da rimisurare sul pc2 | — |
| Voci e fama | decise 4 su 7 | — | — | — | — | — |
| Crescita dei PNG | decise (11/12, scatti pronti 17/12) | superato | superato (un anno a 50 e 500 PNG, sonde verdi) | container ok, pc2 da fare | — | — |
| Mestieri e apprendimento | decise (11/12; mercante 17/12; tarature aperte) | superato | superato (sonde verdi, 500 PNG 30 giorni, 5.000 PNG 1 giorno) | container ok (mese 1,6 s), pc2 da fare | — | — |
| Mercato | Spento e Semplice decisi; scorte spente di base (Mercato 3/3 aperta); Realistico fuori | superato | superato (sonde verdi, 30 giorni) | container ok (mese 4,6 s), pc2 da fare | — | — |
| Routine dei PNG | in attesa (recite D1-D3) | — | — | — | — | — |
| Politica e fazioni | decise 17/12 (8 domande + forma di governo, casate da storia, beni ed eserciti) | tappe 1-2 superato (fazioni, membri, governi, successioni) | tappe 1-2 superato (sonde verdi, 500 PNG un mese) | pc2 rosso su 809f1e3 (giorno 3,5 s, mese 31,6 s); container ora giorno 326 ms, mese 7,6 s: da rimisurare | 2° giro (memoria delle coppie, letture come al tavolo) | — |

## Chi lavora

- Dirigente: thread «Dirigere il capannone dei motori».
- Relazioni: thread «Costruire il motore delle relazioni nel capannone», ramo cantiere/capannone-relazioni.
- Crescita dei PNG: thread «Costruire la crescita dei PNG nel capannone», ramo cantiere/capannone-crescita.
- Mercato: thread «Costruire il mercato nel capannone», ramo cantiere/capannone-mercato.
- Mestieri: thread «Costruire il motore delle professioni nel capannone», ramo cantiere/capannone-professioni.
- Politica e fazioni: thread «Costruire il motore politico nel capannone», ramo cantiere/capannone-politica.
- Misure notturne sul pc2: reparto Collaudo.

## Dove si misura

Nico 17/12/2026: i dati del mondo di NG (campagne, giornale, file del capannone) stanno sull'SSD del pc2 (C:), le
librerie grosse (3D, suoni, immagini) sul D:. Gli obiettivi di `banco/obiettivi.json` si misurano sull'SSD. Sull'HDD
(D:) il giornale e il motore del tempo vanno lenti (un giorno a 500 PNG in 6,4 s): caso limite da rendere usabile più
avanti, con una richiesta al core a parte.
