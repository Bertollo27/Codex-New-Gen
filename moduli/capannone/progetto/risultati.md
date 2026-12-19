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
| RIS-CAP-005 | decisione | fatti lievi sbiaditi | Si riassumono: conteggio per persona, mese, genere e ruolo; restano master e generi che non sbiadiscono; le relazioni scelgono quali (rancorosi ricordano). | Nico card 17/12 09:13; PR 169, 170; relazioni (9) | deciso | |
| RIS-CAP-006 | decisione | obiettivi di tempo | Scatto p95 < 50 ms e mese < 20 s a 500 PNG; giorno < 0,6 s per il singolo motore (paese + motore); con più motori il giorno non ha limite, si misura e sopra 1,5 s nota in `esiti/da-ottimizzare.jsonl`. | Nico 17/12 19:00; PR 216 | deciso | RIS-CAP-007 |
| RIS-CAP-007 | decisione | obiettivi di tempo | Giorno < 0,6 s per ogni giro. | proposta capannone 17/12 | superato | |
| RIS-CAP-008 | decisione | salto a priorità | Nel salto di tempo i dintorni dei giocatori hanno la priorità e si preparano prima del resto (cerchi 1/2/3); proposta di attuazione in `lavori.md`. | Nico 17/12 20:27 Roma; PR 217 | deciso (principio), attuazione in arrivo | |
| RIS-CAP-009 | parola | ricordi del PG | Fuori dal tavolo le posizioni sul telefono sono ricordi del PG: il salto di tempo non le sposta; si aggiornano solo con ciò che il PG vede o sa. | thread mappa del telefono 17/12 | in arrivo (da confermare con Nico) | |
| RIS-CAP-010 | metodo | misura | Il cancello misura di un motore si giudica sul giro «paese + motore»; il carico del paese non si alleggerisce senza scriverlo nel LEGGIMI; tarare sempre sul pc2 (il container è 2-3 volte più veloce). | LEGGIMI; misure 17/12; relazioni (15) | unificato | |
| RIS-CAP-011 | metodo | giornale e disco | WAL a 1000 pagine e 6 MB; righe per persona in tabella piccola travasate in ordine ogni 8192: il costo non cresce con la storia. | PR 191, 204 | unificato | RIS-CAP-012 |
| RIS-CAP-012 | metodo | giornale e disco | WAL a 4000 pagine. | PR 154 | superato | |
| RIS-CAP-013 | metodo | lavoro periodico | Il lavoro settimanale o pesante dei motori si spalma sui giorni (rotazione dal seme) e le sonde del banco girano a ritmo (ora/giorno), scritto nella SCHEDA. | PR 213, 214, 215 | unificato | |
| RIS-CAP-014 | decisione | mercante | Il mercante deve fare profitto; salendo di grado ottiene più sconti fino a rotte automatizzabili e un punto di scambio. | Nico 17/12 08:08; mercato (2); professioni (1) | deciso | |
| RIS-CAP-015 | decisione | dati storici reali | I valori storici reali della Terra sono la base del profilo «realistico»; i pacchetti gioco applicano scostamenti. Solo licenze CC0, pubblico dominio, CC BY. | Nico 17/12 07:19 | deciso | |
| RIS-CAP-016 | decisione | relazioni, scala | Stima −100..+100 in 9 gradini da 20 punti, Neutrale −19..+19. | Nico 11/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-017 | decisione | relazioni, pesi | Fatto lieve ±5, serio ±15, enorme ±40; catalogo dei fatti tarabile. | Nico 11/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-018 | decisione | relazioni, conoscenza | Contano solo i fatti visti, scoperti o noti. | Nico 11/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-019 | decisione | relazioni, chi segna | Segnano gli esiti automatizzati e il master. | Nico 13/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-020 | decisione | relazioni, legami | Quota per tipo di legame: famiglia 0,5, alleanza e fazione 0,25, lavoro 0. | Nico 13/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-021 | decisione | relazioni, PNG fra loro | Fra PNG solo legami e fatti segnati; affinità solo fra chi si conosce. | Nico 13/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-022 | decisione | relazioni, giocatori | I giocatori vedono solo la parola del gradino; le condizioni si scrivono per gradino. | Nico 13/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-023 | decisione | relazioni, memoria | Fatti lievi e medi sbiadiscono in 30 giorni, seri ed enormi restano. | Nico 11/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-024 | decisione | ritocchi del master | Un ritocco è un fatto che si somma, veloce o permanente; i flussi automatici continuano sopra. | Nico 11/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-025 | decisione | relazioni, tratti | Tratti in 4 famiglie (carattere, ideale, legame, difetto); testimone con ideale a ¼; tratti a scadenza (tradimento → diffidente 90 giorni), tolti con l'Annulla. | Nico 11/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-026 | decisione | relazioni, fatti subiti | «Sconfitto e lasciato vivo» −30, «Costretto alla fuga» −20, stimati da chi li subisce. | accordo thread crescita PNG 11/12; relazioni, SCHEDA relazioni | deciso | |
| RIS-CAP-027 | metodo | relazioni, ripetizione | Lo stesso genere alla stessa persona vale ×0,5^(n−1); la chiave include per chi pesa il fatto. | scelta del thread relazioni, SCHEDA | unificato | |
| RIS-CAP-028 | metodo | relazioni, letture | Fatti nuovi in memoria per coppia tenuti dall'ascolto; i vecchi dal giornale entro il confine; memoria legata a giornale.versione. | PR 167, 179, 210 | unificato | |
| RIS-CAP-029 | parola | relazioni | Stima, gradino, motivo, ritocco veloce/permanente, riassunto, confine (significati nella SCHEDA relazioni). | relazioni, SCHEDA relazioni | unificato | |
| RIS-CAP-030 | decisione | Attrezzeria, posto | Angolo del capannone che costruisce e collauda strumenti senza interfaccia; il volto nelle pagine lo fa il distretto della pagina. | Nico 17/12; RIS-ATT-0001 | deciso | |
| RIS-CAP-031 | metodo | strumenti, regole | Un solo originale: manifesto VibeRight «Strumenti e Attrezzeria», R19, R20; la skill ufficio ne ha una copia generata. | RIS-ATT-0002 | unificato | |
| RIS-CAP-032 | decisione | catalogo degli strumenti | attrezzi/catalogo.json, codici ATT fissi mai riusati, una SCHEDA per attrezzo; il Codex di prima resta solo come storico. | card Nico 17/12; PR 218; RIS-ATT-0003 | deciso | |
| RIS-CAP-033 | metodo | strumenti, uscita | Un attrezzo esce verso la sua casa, non verso il core; il file resta dove vive; misura solo se gira nel programma. | accordo dirigente-Attrezzeria 17/12; RIS-ATT-0004 | unificato | |
| RIS-CAP-034 | parola | strumento, forma e scopo | Forma: metodo, script, banco, revisione, servizio. Scopo: produrre, controllare, organizzare, servire. | VibeRight R19/R20; RIS-ATT-0005 | unificato | |
| RIS-CAP-035 | metodo | ufficio, Attrezzeria | Scaffali dell'ufficio da ufficio/attrezzi.json {aggiornato, attrezzi:[{codice,nome,forma,scopo,stato,reparto,dove,cosa,chi}]}. | RIS-ATT-0008 | unificato | |
| RIS-CAP-037 | decisione | crescita, scatti pronti | La crescita dalla simulazione resta «pronta»: icona col numero sul PNG e card di conferma col perché. | Nico 17/12 07:41-07:43; crescita PNG, SCHEDA crescita | deciso | |
| RIS-CAP-038 | decisione | crescita, scatti di storia | Gli scatti legati a condizioni della storia (nodi, eventi, esiti) sono aggiornamenti di stato e partono da soli, come contatori e scadenze. | Nico 17/12 07:43; crescita PNG, SCHEDA crescita | deciso | |
| RIS-CAP-039 | decisione | crescita, PE | PE solo da uno scatto scritto prima (chi, cosa, quanto con tetto, quando), mai da formula. | Nico 11/12; crescita PNG, SCHEDA crescita | deciso | |
| RIS-CAP-040 | decisione | crescita, grado primario | Unico tag obbligatorio: Dormiente fermo, Comprimario 5, Importante 10, Principale 20; tetti slegati dai PG. | Nico 11/12; crescita PNG, SCHEDA crescita | deciso | |
| RIS-CAP-041 | decisione | crescita, tag | Tag accesi, a scadenza o a contatore; tetti sommati, moltiplicatori moltiplicati, il blocco vince. | Nico 11/12; crescita PNG, SCHEDA crescita | deciso | |
| RIS-CAP-042 | decisione | crescita, scene coi PG | Le scene coi PG danno tag e contatori, non PE: Volto noto 3/8/15, Temprato, fuga o sconfitta = megaboost + Umiliato, Nemesi se fino a Ostile verso un PG. | Nico 11/12; crescita PNG, SCHEDA crescita | deciso | |
| RIS-CAP-043 | decisione | crescita e stima | Condizioni per gradino di stima, non per numero; Nemesi vale finché la stima verso il suo PG resta fino a Ostile. | accordo relazioni 11/12; crescita PNG, SCHEDA crescita | deciso | |
| RIS-CAP-044 | decisione | crescita, partenza | Grado da importanza o popolamento, PE dentro il livello, ritmo per grado e ceto (ricco ×1,25, povero ×0,75), Talento, Prodigio, Anziano, Ambizioso/Appagato. | Nico 11/12; crescita PNG, SCHEDA crescita | deciso | |
| RIS-CAP-045 | metodo | crescita, scene sul giornale | Una scena conta solo con un PG del gruppo in chi o in a. | PR 187; crescita PNG, SCHEDA crescita | unificato | |
| RIS-CAP-046 | metodo | crescita, tetto Nemesi | Base = max(grado, livello del PG + 2), gli altri tag sommano sopra (da far vedere a Nico). | crescita PNG, SCHEDA crescita | unificato | |
| RIS-CAP-047 | metodo | PE e pacchetto gioco | Le soglie PE le dà il pacchetto del gioco; il banco usa D&D 5e 2014 come pacchetto di prova. | crescita PNG, SCHEDA crescita | unificato | |
| RIS-CAP-048 | parola | crescita | Fatti crescita-livello, crescita-grado, crescita-megaboost; profili crescita-spenta, ritmo-lento, ritmo-veloce, conferma-niente. | crescita PNG, SCHEDA crescita | unificato | |
| RIS-CAP-049 | decisione | crescita del mercante | Ogni scambio = 1 ora di lavoro; qualità = guadagno sul costo o sconto sul listino; quest ed eventi danno premi fissi; merce rara +25% per grado. | Nico 17/12 09:15; professioni (2); mercato (3) | deciso | |
| RIS-CAP-050 | decisione | mestieri, PG e PNG | Mestieri «solo da PNG» e «anche da PG»; quelli da PG con minigiochi e spunti; un PG non prende i solo-PNG. | Nico 17/12 09:28; PR 168 | deciso | |
| RIS-CAP-051 | decisione | mestieri, rango | Grado + prestigio del mestiere = rango sociale; categorie con tag per grado; accesso libero o con condizioni; un mestiere per classe e per razza; nuovi mestieri (domatore, contraffattore). | Nico 17/12 09:54 | deciso (principio), attuazione proposta in attesa (Doc VJW3zXYtf2ZkQDfsLoGHMS) | |
| RIS-CAP-052 | metodo | mestieri, chi impara | PG da soli; PNG solo reclutati, crescita «pronta» da confermare; premi fissi da soli; grado di mestiere limitato dal grado primario, +1 Talento. | PR 166; professioni, SCHEDA mestieri | unificato | |
| RIS-CAP-053 | metodo | mestieri, formula | ore × 10 × sfida × qualità × mentore 1,5, massimo 120 al giorno, soglie 0/500/2000/6000/15000 (da tarare). | PR 166 | unificato | |
| RIS-CAP-054 | parola | mestieri, gradi | Apprendista, Garzone, Artigiano, Maestro, Gran Maestro. | PR 166 | unificato | |
| RIS-CAP-055 | metodo | fatti fra motori | Fatto unico «scambio» {luogo, merce, quantita, chi, con, quando, origine, forza} scritto da chiunque; «mestiere-grado» {mestiere, grado, da}, vale l'ultimo non annullato; un lavoro senza mestiere vale per il principale. | PR 192-196; mercato (6, 7); professioni (10, 11) | unificato | |
| RIS-CAP-056 | decisione | mercato, profili | Spento = prezzi del manuale; Semplice = soglie di abitanti e lore (abbonda ×0,8, scarseggia ×1,5, sotto 500 abitanti ×1,2); Realistico per ora fuori. | mercato, SCHEDA mercato | unificato (da confermare con Nico) | |
| RIS-CAP-057 | metodo | mercato, scorte e piazze | Scorte spente di base, solo sopra il Semplice: scorta normale per classe di prezzo, recupero 10% al giorno, prezzo entro ×0,5-×2; una piazza per luogo, ereditata e ritoccabile. | mercato, SCHEDA mercato | unificato | |
| RIS-CAP-058 | metodo | dati del mercato | In prova in dati/capannone/<campagna>-mercato.db; nel core listino e piazze in mondo_*, scorte e scambi in gioco_*. | mercato, SCHEDA mercato | unificato | |
| RIS-CAP-059 | metodo | ottimizzazione | Contesto del luogo letto una volta, listini in memoria, SQL preparate una volta; letture a freddo leggere, poi interi solo i fatti utili. | PR 199, 208; mercato (10); politica | unificato | |
| RIS-CAP-060 | decisione | politica, governo | Forma di governo fissa (lore, poi campagna, poi libera); cambia solo con nodi di quest. | Nico 17/12 10:44; politica, SCHEDA politica | deciso | |
| RIS-CAP-061 | decisione | politica, casate | Prima da storia e lore, il seme genera ciò che manca; avi 3 generazioni per le maggiori, 1 per le minori; casate vive stile Crusader Kings. | Nico 17/12; politica, SCHEDA politica | deciso | |
| RIS-CAP-062 | decisione | politica, fazione | Fazione = persona collettiva, sa ciò che sanno i membri (capo 1, dignitario ½, membro ¼). | Nico 17/12 (1A); politica, SCHEDA politica | deciso | |
| RIS-CAP-063 | decisione | politica, card | Card solo per i cambi grossi; morte del reggente = card col successore e i collegamenti di trama. | Nico 17/12 (2B, 5A); politica, SCHEDA politica | deciso | |
| RIS-CAP-064 | decisione | PNG di quest | I PNG legati a quest ed eventi sono immortali: scompaiono 1 mese; segnalazione se muoiono di continuo. | Nico 17/12 (2B); politica, SCHEDA politica | deciso | |
| RIS-CAP-065 | decisione | politica, mosse | Una mossa a settimana per fazione, impatto moderato, catalogo grosso legato alle attitudini. | Nico 17/12 (3); politica, SCHEDA politica | deciso | |
| RIS-CAP-066 | decisione | politica, giocatori | I giocatori vedono solo ciò che sanno o è noto, mai numeri; i titoli stanno sopra i ranghi dei mestieri. | Nico 17/12 (7A, 8A); politica, SCHEDA politica | deciso | |
| RIS-CAP-067 | decisione | politica, beni ed eserciti | Beni che rendono oro; esercito con costo esponenziale come tetto (taratura k=20 del thread, non decisa). | Nico 17/12 10:57; PR 206 | deciso (principio) | |
| RIS-CAP-068 | metodo | politica, influenza e successione | Influenza 0-100 per area, controlla chi supera 50 con 15 di margine; successioni ereditaria, elettiva, nomina, acclamazione, successore morto si ricalcola; stagione delle casate 91 giorni. | PR 180, 194, 197, 200 | unificato | |
| RIS-CAP-069 | parola | politica | Attitudine (8 di base), casata (fazione + fatto «casata»), bilancio (fatto segreto settimanale). | PR 188, 202, 206 | unificato | |
| RIS-CAP-070 | decisione | conoscenza comune | Quando i PG arrivano in un luogo nuovo, il master riceve una proposta su chi sa cosa. | Nico 17/12 (7A), registrata dal coordinatore | deciso | |

## Conflitti aperti

| Codice | Argomento | Le due versioni | Lettura proposta | Fonti |
|---|---|---|---|---|
| RIS-CAP-036 | revisione dei pezzi | pallini sì/no (demo revisione asset) oppure voto 1-10 (ATT-0027, libreria 3D) | voto 1-10 ovunque | Attrezzeria RIS-ATT-0010 |

## Aperti senza conflitto

- «Gradini alti più cari» nelle relazioni: deciso il principio, manca il numero (relazioni).
- Tag di umore momentaneo: spunto di Nico 17/12, solo idea (relazioni).
- Volto noto: oggi conta ogni scena (cast a Principale in circa sei mesi); proposta «una volta per sessione», in attesa dal 17/12 (crescita).
- Mestieri: Allievo, peso dei minigiochi, firma e botteghe, tarature; proposta prestigio 1-5 + grado 0-4 → 5 ranghi, 13 categorie, 5 domande (professioni).
- Mercato: prezzo e quantità con elasticità 0,25/0,5/1 al posto dei gradini; scorte accese e Realistico (da cui dipendono rotte e punto di scambio); quota di vendita 0,5 senza scorte; segni di lore liberi o a tag (mercato).
- Politica: cataloghi provvisori (37 mosse, 18 beni) da far rivedere a Nico; taratura k=20 dell'esercito.

## Da raccogliere

Ogni thread del capannone (relazioni, crescita, mercato, mestieri, politica, Attrezzeria) consegna qui i suoi
risultati (regole decise, metodi, parole nuove) a fine lavoro o a ogni risultato importante.
