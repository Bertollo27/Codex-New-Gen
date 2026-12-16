# Flusso del cantiere Mondo 3D

Progetto del cantiere (CA6, `docs/cantieri.md`): l'originale del flusso completo del 3D di NG, dalle fonti di modelli e
materiali fino all'uso nel Luogo, nella Zona, nell'Atlante e al Tavolo. La parte finale (tappa «Uso») è di massima:
serve a dire cosa la libreria deve garantire. Pagina interattiva ricavata da qui (non lo sostituisce):
https://claude.ai/artifact/WV4ohNTDU5CLeFrLGnMzkd

Approvato in linea di massima da Nico il 16/12/2026. Passi nuovi, tolti o riordinati solo col suo sì.

## Legenda: chi opera

| Chi opera | Quando | Segno |
|---|---|---|
| Utente | solo il master o il giocatore | forma tonda, ocra |
| Utente + Codex | l'utente sceglie, il Codex propone o esegue | rettangolo ocra bordato di scuro |
| Codex | automatico | rettangolo scuro |
| IA | l'IA collegata | esagono rosso mattone |

Anche dove opera il Codex da solo il master vede e può ritoccare tutto (regola dei motori).

## Diagramma

Otto tappe da sinistra a destra; tre corsie: ambienti (materiali, oggetti, kit), comune (vale per tutti) e creature.

```mermaid
flowchart LR
  subgraph T1["1 · Fonti"]
    F1["F1 · Ricette dei materiali"]:::codex
    F2["F2 · Sagome nostre"]:::codex
    F3(["F3 · Catalogo delle misure"]):::utente
    F4(["F4 · Kit CC0 esterni"]):::utente
    F5["F5 · Manichino UAL"]:::insieme
    F6(["F6 · Movimenti UAL"]):::utente
    F7(["F7 · Vestiti e armi"]):::utente
    F8(["F8 · Bestie e mostri"]):::utente
  end
  subgraph T2["2 · Accoglienza"]
    F9["F9 · 1 · Fonte e licenza"]:::codex
    F10["F10 · 2 · Analisi tecnica 3D"]:::codex
    F11{{"F11 · 3 · Tag da lista chiusa"}}:::ia
    F12["F12 · 4 · Nome e codice fisso"]:::codex
    F13(["F13 · 5 · Revisione sui dubbi"]):::utente
  end
  subgraph T3["3 · Scheda e verifiche"]
    F14["F14 · Scheda del pezzo"]:::insieme
    F15["F15 · Varianti di stagione"]:::codex
    F16["F16 · Strato: sfondo o entità"]:::insieme
    F17["F17 · Lettura del rilievo"]:::codex
    F18["F18 · Prove automatiche"]:::codex
    F19["F19 · Campioni a 80°"]:::insieme
    F20["F20 · Scheda della creatura"]:::insieme
    F21["F21 · Limiti dei giunti"]:::insieme
  end
  subgraph T4["4 · Libreria"]
    F22["F22 · Anagrafe comune"]:::codex
    F23["F23 · Magazzino D:\NG-3D"]:::codex
    F24["F24 · Pacchetti per tag"]:::insieme
    F25["F25 · Censimento dei buchi"]:::codex
  end
  subgraph T5["5 · Progetto e arredo"]
    F26["F26 · Progetto grezzo"]:::insieme
    F27["F27 · Arredo da ricette"]:::codex
    F28["F28 · Variante del luogo"]:::codex
    F29["F29 · Chi c'è e cosa fa"]:::codex
  end
  subgraph T6["6 · Montaggio e cottura"]
    F30["F30 · Cottura del luogo"]:::codex
    F31["F31 · Cottura per variante"]:::codex
    F32["F32 · Fotogrammi delle figure"]:::codex
  end
  subgraph T7["7 · Pittura e veli"]
    F33["F33 · Pittura dello sfondo"]:::codex
    F34["F34 · Aiuti del rilievo"]:::insieme
    F35["F35 · Veli del momento"]:::codex
    F36["F36 · Figurina dipinta"]:::codex
  end
  subgraph T8["8 · Uso"]
    F37["F37 · Luogo (BM)"]:::codex
    F38["F38 · Zona"]:::codex
    F39["F39 · Atlante"]:::codex
    F40["F40 · Tavolo"]:::insieme
    F41["F41 · Figure in movimento"]:::codex
  end
  F1 -- "ricetta + campioni" --> F10
  F2 -- "sagoma .py" --> F10
  F3 -- "misure in metri" --> F14
  F4 -- "modello + licenza" --> F9
  F2 -- "nostra, CC0" --> F9
  F5 -- "scheletro e pezzi" --> F10
  F6 -- "clip" --> F10
  F7 -- "capi + licenza" --> F9
  F8 -- "modello + licenza" --> F9
  F9 -- "asset con credito" --> F10
  F10 -- "dati tecnici" --> F11
  F11 -- "tag scelti" --> F12
  F12 -- "codice fisso" --> F13
  F13 -- "pezzo accolto" --> F14
  F13 -- "creatura accolta" --> F20
  F14 -- "pezzo" --> F15
  F14 -- "tipo" --> F16
  F14 -- "combinazioni" --> F18
  F17 -- "materiale" --> F19
  F18 -- "pezzo verificato" --> F22
  F19 -- "campioni giudicati" --> F22
  F15 -- "varianti" --> F22
  F16 -- "strato" --> F22
  F20 -- "scheletro" --> F21
  F20 -- "creatura verificata" --> F22
  F21 -- "manichino con limiti" --> F23
  F22 -- "tag" --> F24
  F22 -- "cosa manca" --> F25
  F25 -- "sagome da fare" --> F2
  F22 -- "pool per tag" --> F27
  F23 -- "file .blend/.glb" --> F30
  F23 -- "manichino, clip" --> F32
  F26 -- "luogo e proprietà" --> F27
  F27 -- "pezzi scelti" --> F28
  F28 -- "variante attiva" --> F30
  F26 -- "progetto" --> F30
  F29 -- "chi e cosa fa" --> F32
  F30 -- "cottura" --> F31
  F30 -- "colore + maschere" --> F33
  F31 -- "varianti" --> F33
  F33 -- "sfondo dipinto" --> F34
  F32 -- "fotogrammi" --> F36
  F33 -- "sfondo" --> F37
  F34 -- "rilievo leggibile" --> F37
  F31 -- "piastrelle" --> F38
  F38 -- "tasselli" --> F39
  F37 -- "sfondo + profondità" --> F40
  F35 -- "veli" --> F40
  F36 -- "figurine" --> F41
  F41 -- "figure" --> F40
  classDef utente fill:#e2a72e,stroke:#e2a72e,color:#1b1508
  classDef insieme fill:#e2a72e,stroke:#111,stroke-width:3px,color:#1b1508
  classDef codex fill:#111,stroke:#111,color:#fff
  classDef ia fill:#c8371e,stroke:#c8371e,color:#fff
```

## Passi

Stato: **fatto**, **in corso**, **da fare**. «Dove» dice a che punto è davvero: nel core, nel modulo, in prova sul pc2,
approvato, proposto (in attesa di Nico) o di massima.


### 1 · Fonti (da dove arriva)

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F1 | Ricette dei materiali (ambienti) | Materiali procedurali nostri, scritti come ricette Blender. Niente texture scaricate (Nico 15/12). Schede e valori mv- nel core dal 15/12 (PR 61); Due livelli: sulla forma la famiglia, la superficie la sceglie il Codex; Pelli, scaglie e pellicce = materiali vivi, a parte. | — | F10 (ricetta + campioni) | Codex: Le ricette sono fisse: il Codex genera da sole tutte le varianti. Una ricetta nuova è lavoro di sviluppo. | fatto | nel core | Completare la libreria dei materiali 3D |
| F2 | Sagome nostre (ambienti) | Oggetti semplici costruiti da noi con varianti di forma, misura e parti. 7 sagome, da 12 a 138 combinazioni valide; Codici sg- e sf-, ricette in blender/oggetti; Prossimo lotto proposto: armadio, scaffale, baule, madia, bancone, camino. | F25 (sagome da fare) | F10 (sagoma .py); F9 (nostra, CC0) | Codex: Il Codex calcola tutte le combinazioni valide di forma, misura e parti. | fatto | nel modulo | Completare la libreria dei materiali 3D |
| F3 | Catalogo delle misure (ambienti) | Le misure vere di ogni tipo di oggetto, riprese dal Codex di prima. Solo numeri, nessun disegno. Una voce diventa «verificata» quando ha la sagoma o il modello; 77 voci ancora senza modello. | — | F14 (misure in metri) | Utente: Le misure le scrive e le corregge l'utente; il Codex le usa e basta. | fatto | nel modulo | Completare la libreria dei materiali 3D |
| F4 | Kit CC0 esterni (ambienti) | Modelli ben fatti presi dalla Libreria 3D disordinata su D:. Entrano solo come forma: ruoli e materiali li mettiamo noi. MegaKit Medieval Village: 111 entrano, 34 tetti da sistemare, 31 fuori; Kenney Castle e KayKit Dungeon fuori (colori in un atlante unico, misure non in metri); Licenze Smith, Tools e RPG ancora da controllare. | — | F9 (modello + licenza) | Utente: L'utente sceglie i pacchetti, li scarica e decide cosa entra. | in corso | in prova sul pc2 | Completare la libreria dei materiali 3D |
| F5 | Manichino UAL (creature) | La base di tutte le figure umanoidi: il manichino UAL a pezzi con mani e piedi spezzati e la testa standard. Viso scolpito bocciato, rifatto a parte; I limiti dei giunti oggi sono solo scritti (card aperta); Studio del manichino = riferimento fisso (Nico 15/12). | — | F10 (scheletro e pezzi) | Utente + Codex: Il Codex tiene pezzi e giunti; l'utente decide la forma e approva. | in corso | in prova sul pc2 | Ordinare la libreria 3D di NG su D |
| F6 | Movimenti UAL (creature) | Le animazioni CC0 sullo scheletro UAL, già in D:\NG-3D. MOV-0001 e MOV-0002; Passano su altri corpi abbinando le ossa per nome. | — | F10 (clip) | Utente: L'utente sceglie quali raccolte di movimenti entrano. | in corso | in prova sul pc2 | Ordinare la libreria 3D di NG su D |
| F7 | Vestiti e armi (creature) | Capi e armi modulari compatibili con UAL. Prova Knight PRV-0001: corpo e vestiti con scheletri separati che ricevono le stesse clip; Codici VES-0001…0073 riservati. | — | F9 (capi + licenza) | Utente: L'utente sceglie capi e armi da portare dentro. | in corso | in prova sul pc2 | Ordinare la libreria 3D di NG su D |
| F8 | Bestie e mostri (creature) | Per le creature non umane manca ancora la scelta della fonte. Proposta: ricetta unica per famiglia, normalizzate in Blender (misura vera, camera e luce uguali); In attesa della risposta di Nico. | — | F9 (modello + licenza) | Utente: L'utente sceglie la fonte per ogni famiglia di bestie. | da fare | proposto, in attesa di Nico | Creare una libreria 3D coerente di creature |

### 2 · Accoglienza (5 passi RV8)

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F9 | 1 · Fonte e licenza (comune) | Si legge da dove arriva, la licenza e chi va citato. Solo CC0, pubblico dominio e CC BY. I dati della fonte si traducono col dizionario dei sinonimi. | F4 (modello + licenza); F2 (nostra, CC0); F7 (capi + licenza); F8 (modello + licenza) | F10 (asset con credito) | Codex: Il Codex legge licenza e autori e traduce i dati della fonte coi sinonimi. | da fare | approvato | Costruire cassaforte e centralino (librerie del core) |
| F10 | 2 · Analisi tecnica 3D (comune) | L'unico passo che cambia per tipo di asset. Per il 3D controlla misure vere, una parte per slot di materiale, mesh chiuse; per le creature ossa e scala. Il passo del kit (2 m) contro la casella (1,5 m); Colori in un atlante unico = fuori. | F1 (ricetta + campioni); F2 (sagoma .py); F5 (scheletro e pezzi); F6 (clip); F9 (asset con credito) | F11 (dati tecnici) | Codex: Il Codex misura il modello e lo scarta o lo accetta con regole fisse. | in corso | in prova sul pc2 | Completare la libreria dei materiali 3D |
| F11 | 3 · Tag da lista chiusa (comune) | L'IA sceglie solo fra parole già esistenti del vocabolario unico e dice quanto è sicura. Vocabolario a faccette proposto, in attesa. | F10 (dati tecnici) | F12 (tag scelti) | IA: L'IA sceglie i tag solo dalla lista chiusa e dice quanto è sicura. | da fare | approvato | Costruire cassaforte e centralino (librerie del core) |
| F12 | 4 · Nome e codice fisso (comune) | Il codice si compone senza IA e non cambia se l'asset si rinomina o si sposta. Prefissi in condiviso/prefissi.json; Cartella ricavata dal nome dell'export. | F11 (tag scelti) | F13 (codice fisso) | Codex: Il codice si compone senza IA, sempre uguale. | fatto | nel core | Costruire cassaforte e centralino (librerie del core) |
| F13 | 5 · Revisione sui dubbi (comune) | Nico guarda solo quello su cui l'automatico non è sicuro; ogni correzione diventa un esempio. Pagine con miniature e scelte nel db (MegaKit, modelli 3D). | F12 (codice fisso) | F14 (pezzo accolto); F20 (creatura accolta) | Utente: L'utente guarda solo i dubbi; ogni correzione diventa un esempio. | da fare | approvato | Completare la libreria dei materiali 3D |

### 3 · Scheda e verifiche (cosa sa fare)

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F14 | Scheda del pezzo (ambienti) | Il cuore della libreria: cosa è il pezzo e come può cambiare. Ruoli per parte con il loro materiale (scala in pietra + corrimano in legno); Dove: ceto, ordine, condizione; esclusioni; Stati: integro, sbilenco, rovesciato; Posti d'uso e ostacoli per le figure. | F3 (misure in metri); F13 (pezzo accolto) | F15 (pezzo); F16 (tipo); F18 (combinazioni) | Utente + Codex: Il Codex compila la scheda dai dati dell'accoglienza; l'utente corregge ruoli, dove ed esclusioni. | fatto | nel modulo | Completare la libreria dei materiali 3D |
| F15 | Varianti di stagione (ambienti) | Ogni pezzo ha le sue varianti; il motore del tempo dice la stagione e il pezzo cambia variante. Il master può forzarla; Alberi con l'asse «stagione» del fogliame, proposto. | F14 (pezzo) | F22 (varianti) | Codex: Il Codex prepara le varianti; l'utente può forzarne una. | da fare | approvato | Completare la libreria dei materiali 3D |
| F16 | Strato: sfondo o entità (ambienti) | Cosa resta cotto nello sfondo e cosa diventa una figura slegata (porta, cassa, sedia). Default dal tipo, ritoccabile sulla forma. | F14 (tipo) | F22 (strato) | Utente + Codex: Il default viene dal tipo; l'utente lo cambia sulla singola forma. | da fare | proposto, in attesa di Nico | Completare la libreria dei materiali 3D |
| F17 | Lettura del rilievo (ambienti) | Un gruppo comune su ogni materiale perché il rilievo si legga dall'alto come nelle trame dipinte. Prova luce dipinta: pietra troppo chiara, forza da scegliere. | — | F19 (materiale) | Codex: Il gruppo di lettura del rilievo si applica da solo a ogni materiale. | in corso | in prova sul pc2 | Completare la libreria dei materiali 3D |
| F18 | Prove automatiche (ambienti) | La libreria si controlla da sola: accoppiate senza senso escluse, ogni uso coperto da almeno una superficie. Taglio dei muri a 2,2 m con i capi chiusi; Copertura per uso nel core (materiale.copertura). | F14 (combinazioni) | F22 (pezzo verificato) | Codex: Le prove girano da sole e segnalano i buchi. | fatto | nel core | Completare la libreria dei materiali 3D |
| F19 | Campioni a 80° (ambienti) | Ogni valore viene cotto in un campione con la camera della campagna, per giudicarlo a occhio. materiale.campioni.* nel core. | F17 (materiale) | F22 (campioni giudicati) | Utente + Codex: Il Codex cuoce i campioni, l'utente li giudica. | fatto | nel core | Completare la libreria dei materiali 3D |
| F20 | Scheda della creatura (creature) | Non esiste ancora: oggi le creature hanno solo un codice in D:\NG-3D. Servirebbe come la scheda del pezzo: misura vera, scheletro, vestiti ammessi, materiali vivi, stati (in piedi, a terra, morto). | F13 (creatura accolta) | F21 (scheletro); F22 (creatura verificata) | Utente + Codex: Il Codex compila dai dati dello scheletro; l'utente completa e approva. | da fare | di massima | Creare una libreria 3D coerente di creature |
| F21 | Limiti dei giunti (creature) | I limiti anatomici veri sulle ossa, così nessun movimento piega un arto oltre il possibile. Card «applico i limiti?» in attesa; Profili matrioska: realistico, cartone, acrobata, spento. | F20 (scheletro) | F23 (manichino con limiti) | Utente + Codex: Il Codex applica i limiti; l'utente sceglie il profilo (realistico, cartone, acrobata, spento). | da fare | proposto, in attesa di Nico | Ordinare la libreria 3D di NG su D |

### 4 · Libreria (anagrafe e magazzino)

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F22 | Anagrafe comune (comune) | L'elenco unico di ciò che sta nella libreria, fuori da tutte le campagne, coi crediti e le revisioni. Ogni campagna la accende coi tag; Indice in memoria per processo (limite noto). | F18 (pezzo verificato); F19 (campioni giudicati); F15 (varianti); F16 (strato); F20 (creatura verificata) | F24 (tag); F25 (cosa manca); F27 (pool per tag) | Codex: L'anagrafe si aggiorna da sola a ogni asset accolto. | fatto | nel core | Costruire cassaforte e centralino (librerie del core) |
| F23 | Magazzino D:\NG-3D (comune) | Programmi, manichini, movimenti e vestiti davvero usati, ognuno in un posto solo. Codici suoi: PRG, MAN, MOV, VES…; Entra solo ciò che Nico chiede o che si usa davvero; Vedi domanda 1: due indici. | F21 (manichino con limiti) | F30 (file .blend/.glb); F32 (manichino, clip) | Codex: Il Codex copia e cataloga i file usati davvero. | in corso | in prova sul pc2 | Ordinare la libreria 3D di NG su D |
| F24 | Pacchetti per tag (comune) | Un pacchetto è un filtro salvato sui tag, più le eccezioni a mano. Stile del mondo e stile della resa come tag. | F22 (tag) | — | Utente + Codex: L'utente salva un filtro sui tag e aggiunge le eccezioni a mano. | da fare | proposto, in attesa di Nico | Costruire cassaforte e centralino (librerie del core) |
| F25 | Censimento dei buchi (comune) | Quello che il catalogo chiede e la libreria non ha diventa il lavoro dopo. 77 voci senza modello → sagome nuove. | F22 (cosa manca) | F2 (sagome da fare) | Codex: Il Codex confronta catalogo e libreria e scrive cosa manca. | da fare | approvato | Completare la libreria dei materiali 3D |

### 5 · Progetto e arredo (cosa c'è nel luogo)

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F26 | Progetto grezzo (ambienti) | Il luogo fatto di forme base in scala vera, con scritte su ogni forma le proprietà che la cottura legge. Muri dritti e curvi, Annulla, glTF con le proprietà; Terreno a griglia d'altezze, proposto. | — | F27 (luogo e proprietà); F30 (progetto) | Utente + Codex: L'utente disegna, oppure il Codex genera dal progetto di zona e l'utente ritocca. | fatto | nel modulo | Completare la libreria dei materiali 3D |
| F27 | Arredo da ricette (ambienti) | Il Codex riempie il luogo pescando dalla libreria con ceto, ordine e condizione ereditati dal luogo. Prima gli oggetti singoli, le composizioni dopo. | F22 (pool per tag); F26 (luogo e proprietà) | F28 (pezzi scelti) | Codex: Il Codex arreda pescando dalla libreria; il master ritocca pezzo per pezzo. | da fare | di massima | Progettare le BM costruite in 3D |
| F28 | Variante del luogo (ambienti) | Quale variante di ogni pezzo vale adesso. Stagione dall'evento tempo.stagione.cambiata del core; Il master può forzarla. | F27 (pezzi scelti) | F30 (variante attiva) | Codex: La stagione arriva dal motore del tempo; il master può forzarla. | da fare | approvato | Completare la libreria dei materiali 3D |
| F29 | Chi c'è e cosa fa (creature) | Le figure nel luogo vengono dalle recite dei PNG; la libreria dà i posti d'uso dove sedersi, lavorare, dormire. | — | F32 (chi e cosa fa) | Codex: Le figure arrivano dalle recite dei PNG. | da fare | di massima | Flusso 3D (questo cantiere) |

### 6 · Montaggio e cottura (Blender, camera 80°)

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F30 | Cottura del luogo (ambienti) | Blender lanciato dal modulo cuoce il progetto con la camera della campagna. Camera fissata a 80° per Atlante, Zona e Luogo; 100 px/m; Osteria 15 s, villaggio 4 min sul pc2; Va portato al centralino (messa in regola del modulo). | F23 (file .blend/.glb); F28 (variante attiva); F26 (progetto) | F31 (cottura); F33 (colore + maschere) | Codex: Il Codex lancia Blender e cuoce. | fatto | nel modulo | Completare la libreria dei materiali 3D |
| F31 | Cottura per variante (ambienti) | Lo sfondo lento si cuoce prima, a piastrelle, di notte; gli imprevisti si cuociono al volo. 4-8 varianti per mappa. | F30 (cottura) | F33 (varianti); F38 (piastrelle) | Codex: Il Codex decide cosa cuocere prima e lo fa a PC libero. | da fare | proposto, in attesa di Nico | Completare la libreria dei materiali 3D |
| F32 | Fotogrammi delle figure (creature) | Ogni clip ripresa nelle direzioni con la stessa camera e luce del luogo, fondo trasparente. Pool di 35 clip in 4 direzioni già girato; Maschere fronte/retro, mani e piedi per la pittura. | F23 (manichino, clip); F29 (chi e cosa fa) | F36 (fotogrammi) | Codex: Il Codex riprende ogni clip in tutte le direzioni. | in corso | in prova sul pc2 | Creare una libreria 3D coerente di creature |

### 7 · Pittura e veli (lo stile)

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F33 | Pittura dello sfondo (ambienti) | Lo stile dipinto si dà alla fine, una volta, su tutto: così materiali e pezzi restano neutri. Nella demo osteria: filtro + inchiostro dai contorni + ombra di contatto; ArmorPaint e Ucupaint per la pittura sul modello: da decidere dove. | F30 (colore + maschere); F31 (varianti) | F34 (sfondo dipinto); F37 (sfondo) | Codex: Lo stile si dà da solo, uguale per tutto. | da fare | approvato | Progettare le BM costruite in 3D |
| F34 | Aiuti del rilievo (ambienti) | Salti netti leggibili: bordo sempre acceso, tratteggio e curve di livello a richiesta del master. | F33 (sfondo dipinto) | F37 (rilievo leggibile) | Utente + Codex: Il bordo è sempre acceso; tratteggio e livelli li accende il master. | da fare | proposto, in attesa di Nico | Completare la libreria dei materiali 3D |
| F35 | Veli del momento (comune) | Non si cuociono: sono veli leggeri messi al Tavolo sopra lo sfondo. L'ora è solo un velo di colore (Nico 04/12). | — | F40 (veli) | Codex: Ora, meteo e luce arrivano dai motori; il master li cambia dal pannello Situazione. | da fare | approvato | Progettare le BM costruite in 3D |
| F36 | Figurina dipinta (creature) | La stessa pittura dello sfondo sulle figure, così non sembrano incollate. Ombra stirata calcolata al Tavolo. | F32 (fotogrammi) | F41 (figurine) | Codex: La stessa pittura dello sfondo, da sola. | da fare | proposto, in attesa di Nico | Creare una libreria 3D coerente di creature |

### 8 · Uso (nel programma)

| Codice | Passo | Cosa fa | Riceve | Passa a | Chi opera | Stato | Dove | Thread |
|---|---|---|---|---|---|---|---|---|
| F37 | Luogo (BM) (ambienti) | La mappa dove si gioca: sfondo cotto, tetto da togliere, entità sopra. | F33 (sfondo); F34 (rilievo leggibile) | F40 (sfondo + profondità) | Codex: Il Codex compone il Luogo dalle cotture. | da fare | di massima | Progettare le BM costruite in 3D |
| F38 | Zona (ambienti) | Più luoghi insieme, cotti a piastrelle con meno pixel per metro. | F31 (piastrelle) | F39 (tasselli) | Codex: Il Codex compone la Zona a piastrelle. | da fare | di massima | Progettare le BM costruite in 3D |
| F39 | Atlante (ambienti) | Il mondo intero non si cuoce: si materializza a tasselli dove si gioca. | F38 (tasselli) | — | Codex: Il Codex materializza i tasselli dove si gioca. | da fare | di massima | Flusso 3D (questo cantiere) |
| F40 | Tavolo (comune) | Tutto insieme, veloce, col master che può ritoccare qualunque cosa: veloce per un momento, o permanente. Occlusione con la profondità, buco nel tetto; Cambio stagione = cambio variante, senza ricuocere. | F37 (sfondo + profondità); F35 (veli); F41 (figure) | — | Utente + Codex: Il Codex tiene tutto in movimento; il master vede e può tutto, veloce o permanente. | da fare | di massima | Progettare le BM costruite in 3D |
| F41 | Figure in movimento (creature) | Le figure si muovono fra gli ostacoli, si siedono sui posti d'uso e passano dietro le cose giuste. Nella demo: A* sugli ostacoli e occlusione per pezzo. | F36 (figurine) | F40 (figure) | Codex: Le figure si muovono e si siedono da sole; il master le prende quando vuole. | da fare | di massima | Progettare le BM costruite in 3D |

## Cosa la libreria deve garantire

| Garanzia | Perché | La mettono | La usano |
|---|---|---|---|
| Misure vere in metri | Tutto si monta senza riscalare. | F3, F10, F14 | F30, F37, F41 |
| Ruoli per parte col materiale | Ogni parte si veste da sola. | F2, F4, F14 | F27, F30 |
| Codice fisso e tag a liste chiuse | Chiamate dirette, niente ricerche. | F11, F12, F22 | F27, F24 |
| Dove ed esclusioni | Ceto, ordine, condizione: niente pezzi fuori posto. | F14, F18 | F27, F28 |
| Stati delle entità | Integro, sbilenco, rovesciato. | F14 | F40, F36 |
| Varianti di stagione e condizione | Il luogo cambia col tempo. | F15 | F28, F31, F40 |
| Strato: sfondo o entità | Cosa si muove resta slegato. | F16 | F30, F40 |
| Leggibile a 80° | Rilievo e salti netti dall'alto. | F17, F19 | F33, F34 |
| Tempo di cottura noto | Per decidere cosa cuocere prima. | F30 | F31, F38 |
| Licenza e credito | Vendibile, con i crediti giusti. | F9, F22 | F24 |
| Posti d'uso e ostacoli | Dove ci si siede e dove non si passa. | F14 | F29, F41 |
| Ossa e scala comuni | Ogni corpo, vestito e clip si incastra. | F5, F6, F20, F21 | F32, F41 |

Se un passo che usa una garanzia non ha chi la mette, è un buco da chiudere prima del collegamento.

