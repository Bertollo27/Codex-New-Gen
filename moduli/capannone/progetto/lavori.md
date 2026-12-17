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
| Politica e fazioni | decise 17/12 (8 domande + forma di governo, casate da storia, beni ed eserciti) | tappe 1-5 superato (fazioni, governi, successioni, casate, influenza, mosse) | tappe 1-5 superato (sonde verdi, anche nel giro «tutto insieme») | giro intero pc2 su a60b440: politica 3,3 s al mese ma cresce con la storia (55 → 194 ms al giorno); paese,politica container mese 8,5 s | 3° giro unito (PR 200); prossimo: crescita con la storia | — |

## Salto di un giorno a priorità (Nico, 17/12/2026 sera)

Regola decisa: nel salto di tempo ciò che circonda i giocatori ha la priorità; non si aspetta che tutto il mondo abbia
finito, ma si prepara prima l'ambiente intorno ai giocatori. Proposta del dirigente, da fare nel capannone:
1. **Cerchi di priorità** per ogni salto: 1 = luoghi dove stanno i PG e chi c'è (PNG presenti, botteghe, fazioni
   del posto); 2 = luoghi vicini (entro un giorno di cammino); 3 = resto del mondo.
2. Ogni motore lavora a fette: prima il cerchio 1 (il tavolo si sblocca appena finisce), poi 2 e 3 dietro, senza
   bloccare il master; un fatto del cerchio 3 che tocca un PNG del cerchio 1 arriva come fatto nuovo, come ora.
3. Sul banco: nuova misura «dintorni pronti» (tempo fino alla fine del cerchio 1) accanto al salto intero; obiettivo
   proposto 0,6 s per il cerchio 1 con tutti i motori insieme.
4. Serve dal core il «dove sono i PG» e, più avanti, l'evento di tempo a fette: richiesta al core solo quando la
   prova nel banco funziona (una richiesta sola, con Passaporto e card).
Cosa tiene in memoria il telefono per la mappa esplorabile fuori dal tavolo lo decide la demo del telefono (thread a
parte): quando c'è, il cerchio 1 prepara anche quei dati.

## Chi lavora

- Dirigente: thread «Dirigere il capannone dei motori».
- Relazioni: thread «Costruire il motore delle relazioni nel capannone», ramo cantiere/capannone-relazioni.
- Crescita dei PNG: thread «Costruire la crescita dei PNG nel capannone», ramo cantiere/capannone-crescita.
- Mercato: thread «Costruire il mercato nel capannone», ramo cantiere/capannone-mercato.
- Mestieri: thread «Costruire il motore delle professioni nel capannone», ramo cantiere/capannone-professioni.
- Politica e fazioni: thread «Costruire il motore politico nel capannone», ramo cantiere/capannone-politica.
- Attrezzeria (catalogo degli strumenti, `attrezzi/`): thread «Coordinare il reparto Attrezzeria», ramo cantiere/capannone-attrezzeria.
- Misure notturne sul pc2: reparto Collaudo.

## Dove si misura

Nico 17/12/2026: i dati del mondo di NG (campagne, giornale, file del capannone) stanno sull'SSD del pc2 (C:), le
librerie grosse (3D, suoni, immagini) sul D:. Gli obiettivi di `banco/obiettivi.json` si misurano sull'SSD. Sull'HDD
(D:) il giornale e il motore del tempo vanno lenti (un giorno a 500 PNG in 6,4 s): caso limite da rendere usabile più
avanti, con una richiesta al core a parte.
