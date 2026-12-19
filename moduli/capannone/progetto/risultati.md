# Registro dei risultati del capannone (U16)

Norma U16 dell'ufficio (Nico 19/12/2026, «Sì, così», testo in `fondamenta/in-prova/unificazione.md`): i thread del
capannone consegnano i loro risultati al dirigente, non a Nico né agli altri thread. Il dirigente chiarisce, unisce i
doppioni, segna i conflitti con una lettura proposta. A Nico si consegnano solo righe «unificato» e «deciso»; i
conflitti a parte, come domande. Un risultato «in conflitto» non si usa finché non è deciso. Le ricerche vanno
all'archivista (thread «Tenere l'archivio delle ricerche»). Codici RIS-CAP-nnn fissi, mai riusati.

Stati: in arrivo › unificato › in conflitto › deciso › superato.

| Codice | Genere | Argomento | Testo | Fonti | Stato | Sostituisce |
|---|---|---|---|---|---|---|
| RIS-CAP-001 | decisione | capannone | Solo motori, subito nel back senza demo; 4 cancelli (test, funzionamento, misura pc2, ottimizzazione), poi filtro e main con card per il core. | Nico card 17/12 06:57 UTC; LEGGIMI | deciso | |
| RIS-CAP-002 | decisione | piano dei motori | Cappello = giornale dei fatti; filoni relazioni, crescita, mercato, mestieri, politica; routine/viaggi dopo le recite; alla fine «tutto insieme». | Nico 17/12 07:07 «si» | deciso | |
| RIS-CAP-003 | decisione | dati dei motori | Dati dei motori in prova in `dati/capannone/<campagna>.db`, non nel file della campagna; una sola richiesta al core fino a main (PR 149). | dirigente, Nico 17/12; PR 149 | deciso | |
| RIS-CAP-004 | decisione | disco | Dati del mondo di NG sull'SSD C:, librerie grosse sul D:; gli obiettivi si misurano sull'SSD del pc2. | Nico 17/12 08:01 | deciso | |
| RIS-CAP-005 | decisione | fatti lievi sbiaditi | Si riassumono: conteggio per persona, mese, genere e ruolo; restano master e generi che non sbiadiscono; le relazioni scelgono quali (rancorosi ricordano). | Nico card 17/12 09:13; PR 169, 170 | deciso | |
| RIS-CAP-006 | decisione | obiettivi di tempo | Scatto p95 < 50 ms e mese < 20 s a 500 PNG; giorno < 0,6 s per il singolo motore (paese + motore); con più motori il giorno non ha limite, si misura e sopra 1,5 s nota in `esiti/da-ottimizzare.jsonl`. | Nico 17/12 19:00; PR 216 | deciso | RIS-CAP-007 |
| RIS-CAP-007 | decisione | obiettivi di tempo | Giorno < 0,6 s per ogni giro. | proposta capannone 17/12 | superato | |
| RIS-CAP-008 | decisione | salto a priorità | Nel salto di tempo i dintorni dei giocatori hanno la priorità e si preparano prima del resto (cerchi 1/2/3); proposta di attuazione in `lavori.md`. | Nico 17/12 20:27 Roma; PR 217 | deciso (principio), attuazione in arrivo | |
| RIS-CAP-009 | parola | ricordi del PG | Fuori dal tavolo le posizioni sul telefono sono ricordi del PG: il salto di tempo non le sposta; si aggiornano solo con ciò che il PG vede o sa. | thread mappa del telefono 17/12 | in arrivo (da confermare con Nico) | |
| RIS-CAP-010 | metodo | misura | Il cancello misura di un motore si giudica sul giro «paese + motore»; il carico del paese non si alleggerisce senza scriverlo nel LEGGIMI; tarare sempre sul pc2 (il container è 2-3 volte più veloce). | LEGGIMI; misure 17/12 | unificato | |
| RIS-CAP-011 | metodo | giornale e disco | WAL a 1000 pagine e 6 MB; righe per persona in tabella piccola travasate in ordine ogni 8192: il costo non cresce con la storia. | PR 191, 204 | unificato | RIS-CAP-012 |
| RIS-CAP-012 | metodo | giornale e disco | WAL a 4000 pagine. | PR 154 | superato | |
| RIS-CAP-013 | metodo | lavoro periodico | Il lavoro settimanale o pesante dei motori si spalma sui giorni (rotazione dal seme) e le sonde del banco girano a ritmo (ora/giorno), scritto nella SCHEDA. | PR 213, 214, 215 | unificato | |
| RIS-CAP-014 | decisione | mercante | Il mercante deve fare profitto; salendo di grado ottiene più sconti fino a rotte automatizzabili e un punto di scambio. | Nico 17/12 08:08 | deciso | |
| RIS-CAP-015 | decisione | dati storici reali | I valori storici reali della Terra sono la base del profilo «realistico»; i pacchetti gioco applicano scostamenti. Solo licenze CC0, pubblico dominio, CC BY. | Nico 17/12 07:19 | deciso | |

## Conflitti aperti

Nessuno al 19/12/2026.

## Da raccogliere

Ogni thread del capannone (relazioni, crescita, mercato, mestieri, politica, Attrezzeria) consegna qui i suoi
risultati (regole decise, metodi, parole nuove) a fine lavoro o a ogni risultato importante.
