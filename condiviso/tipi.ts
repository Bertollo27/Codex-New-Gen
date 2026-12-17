// I TIPI che server e interfaccia si scambiano. Qui solo forme di dati, mai logica: il front li importa con
// `import type` (lo controlla test/front-senza-logica.test.ts).

import type { CodiceErrore } from './errori.ts'

/** Una schermata del programma: l'id di una voce dell'albero di navigazione (lo decide il server). */
export type Schermata = string

/** Una voce del pannello di navigazione a sigillo: una schermata con il suo sottogruppo (il giro dopo). */
export interface VoceNavigazione {
  id: Schermata
  nome: string
  icona?: string // un simbolo scritto a mano in Plasma (le pagine del sigillo non hanno icone della legenda)
  figli: VoceNavigazione[]
}

/** Il sigillo di cera: raggio e posizione del centro in pixel dall'angolo in alto a sinistra della finestra
 *  (il centro può stare fuori schermo: si vede solo la parte di cera che resta dentro). */
export interface FormaSigillo { raggio: number; x: number; y: number; attivazione: number } // attivazione: raggio dell'area che apre il sigillo al passaggio del mouse

/** La forma delle raggiere del sigillo, plasmabile: il sigillo stesso, lo spessore di ogni giro (in pixel, uno per giro: tanti giri
 *  quanti sono gli spessori), quanto spazio in più prende la sezione aperta, l'arco coperto (gradi, 0 = verso destra,
 *  90 = verso il basso) e lo stacco fra due giri. */
export interface FormaRaggiere { sigillo: FormaSigillo; spessori: number[]; pesoAperta: number; da: number; a: number; stacco: number }

/** Il pannello di navigazione com'è salvato: albero delle schermate e forma delle raggiere, con la versione. */
export interface Navigazione { versione: number; albero: VoceNavigazione[]; forma: FormaRaggiere }

/** Cosa mostra una schermata: il suo nome e la strada dal primo giro, l'ambiente (storia, officina, tavolo: dà l'aspetto),
 *  il nodo della mappa di progetto a cui rimanda e se è ancora da progettare. */
export interface Pagina { schermata: Schermata; nome: string; percorso: string[]; ambiente: string; stato: 'da-progettare' | 'in-prova'; cosa: string; nodo?: string; tool?: Tool; tab?: Schermata; bacheca?: Schermata } // tab: dove porta il tasto Tab (la vista dopo dello stesso tool); bacheca: la Bacheca dove portano i gesti (per la preparazione in Officina, quella del Tavolo)
/** I tool che una pagina può mostrare (il resto della pagina sono i tasselli di Plasma). */
export type Tool = 'bolle-mappa' | 'bolle-glifo' | 'bacheca' | 'preparazione' | 'suono' | 'superfici' | 'zone-bm' | 'luogo'

// ---------- tool a bolle (Mappa, Glifo, Bacheca) ----------
export type FamigliaBolla = 'pg' | 'png' | 'quest' | 'luogo' | 'ogg'
/** Una bolla: sulla Mappa un punto (o l'area, se è un luogo) in metri, oppure null se non ha un posto (una quest);
 *  nel Glifo il suo posto nella tela delle bolle (un luogo è un cerchio che contiene). */
export interface Bolla {
  id: string; nome: string; f: FamigliaBolla; dentro: string | null; stato?: string
  mappa: { x: number; y: number; w?: number; h?: number } | null
  glifo: { x: number; y: number; r?: number }
}
export interface LegameBolle { a: string; b: string; grado: 1 | 2 | 3; tipo: string }
export interface MondoBolle {
  bolle: Bolla[]; legami: LegameBolle[]
  tipiLegame: { id: string; nome: string; colore: string }[]
  categorie: { id: FamigliaBolla; nome: string; colore: string }[]
  percorsi: Record<string, string[]> // le tappe di una quest, in ordine
  carattere: Record<FamigliaBolla, string>
}
/** Il contesto che decide quali petali nascono. */
export interface ContestoPetali { ambiente: 'officina' | 'tavolo'; momento: 'esplorazione' | 'combattimento'; schermata: 'mappa' | 'glifo' | 'bacheca' }
export type StatoVoce = 'attiva' | 'vicina' | 'riserva'
/** Una voce di una foglia (un dialogo, una descrizione per ambito): lo stato lo decide la situazione. */
export interface VocePetalo { id: string; nome: string; testo: string; stato: StatoVoce; ambito: string; colore?: string; fondamentale?: boolean }
/** Un petalo: un campo della scheda che nasce dalla ricetta del tipo. icona = il codice fisso della sua icona nella legenda (gi-XXXX), vuoto se non ne ha. */
export interface Petalo {
  id: string; nome: string; k: string; icona: string; colore: string; testo: string; figli: Petalo[]
  voci?: VocePetalo[]; conta?: Record<StatoVoce, number>; stato?: StatoVoce
}
/** Una foglia della scheda intera: un petalo, anche se nel contesto non nasce, con la regola che dice quando nasce. */
export interface Foglia extends Petalo { nasce: boolean; quando: string }
/** Il fuoco comune: la bolla in focus, la catena dei petali aperti, chi le è vicino e il carattere del suo tipo. */
export interface Fuoco { id: string | null; aperti: string[]; vicini: string[]; carattere?: string }

/** Una campagna nell'ingresso «Le mie campagne»: il gioco su cui poggia e il ruolo di chi la apre. */
export interface Campagna { id: string; nome: string; gioco: string; ruolo: 'master' | 'giocatore'; descrizione: string }

// ---------- Bacheca ----------
export type Fascia = 'tenute' | 'adesso' | 'recenti' | 'dormienti'
export type ProfiloPulizia = 'spento' | 'leggero' | 'ordinato' | 'stretto'
/** Una carta del registro: la scheda in breve e cosa ci hai fatto. riapre = la sezione dove l'avevi lasciata. */
export interface CartaBacheca { id: string; nome: string; f: FamigliaBolla; tipo: string; stato: string; pin: boolean; scritta: boolean; passaggio: boolean; fa: string; riapre?: string }
/** La Bacheca come la disegna la pagina: tutto già deciso dal server. */
export interface Bacheca {
  pronta: { id: string; nome: string; f: FamigliaBolla; giaDentro: boolean } | null
  scena: string; ora: string; profilo: ProfiloPulizia; profili: { id: ProfiloPulizia; nome: string }[]
  fissati: { id: string; f: FamigliaBolla; nome: string }[]
  tenute: CartaBacheca[]; adesso: CartaBacheca[]; recenti: CartaBacheca[]; dormienti: { filo: string; carte: CartaBacheca[] }[]
  uscite: { id: string; nome: string; ora: string }[]; mosse: string[]; annullabile: boolean; attesa: string | null
  aperta: string | null; sezione: string | null; pila: number
}
/** La scheda intera aperta sopra la Bacheca. */
export interface Scheda {
  id: string; nome: string; f: FamigliaBolla; tipo: string; stato: string; tenuta: boolean | null; sezione: string | null; indietro: boolean // tenuta null: in Officina non si tiene
  foglie: Foglia[]; fissati: string[]; collegati: { id: string; nome: string; f: FamigliaBolla }[]
}

/** Officina: una scheda della scaletta e le sue sezioni ancora vuote. */
export interface CartaPrep { id: string; nome: string; f: FamigliaBolla; tipo: string; stato: string; manca: { sezione: string; nome: string }[] }
/** Officina: la preparazione della prossima sessione, già decisa dal server. */
export interface Preparazione {
  gruppi: { id: string; nome: string; spiega: string; carte: CartaPrep[] }[]; pronte: number; totale: number
  fuori: { id: string; nome: string; f: FamigliaBolla }[]; aperta: string | null; sezione: string | null; pila: number
}

/** Un'icona della legenda: codice fisso, a che gruppo appartiene e se il suo perimetro prende il colore della matrioska. */
export interface IconaLegenda { id: string; nome: string; gruppo: string; matrioska: boolean; codice: string; svg: string }
/** Il livello della matrioska da cui viene un valore: colora il perimetro delle icone che lo rappresentano. */
export type LivelloMatrioska = 'gioco' | 'campagna' | 'scheda' | 'permanente' | 'veloce'

/** Un'azione del catalogo, come la vede l'interfaccia. */
export interface VoceCatalogo { nome: string; descrizione: string; area: string; simulata?: boolean }

/** Una nota o un messaggio di chat lasciato su una pagina (pannello «Note»); tassello resta per le note vecchie di Plasma. */
export interface Nota {
  id: number
  schermata: Schermata
  tassello: string | null
  testo: string
  tipo: 'nota' | 'chat'
  da: 'nico' | 'claude'
  quando: string
  fatta: boolean
}

/** Un pezzo che aspetta (sigillo d'attesa): posto in coda (1 = il prossimo, null = già partito), avanzamento 0-1 se noto, da quando (ms). */
export interface Attesa { id: string; posto: number | null; avanzamento: number | null; da: number }

/** Cosa si manda al server per eseguire un'azione, e cosa torna. */
export interface Richiesta { nome: string; dati?: unknown }
export type Risposta = { ok: true; esito: unknown } | { ok: false; errore: string; codice: CodiceErrore }

// ---------- nucleo: cassaforte e centralino (15/12/2026, specs/001-cassaforte-centralino) ----------
/** Le spine del centralino: una per tipo di asset, non una per servizio. */
/** Le spine: i tipi di asset per la ricerca comune, più la posta (solo spedire). */
export type Spina = 'suoni' | 'spartiti' | 'immagini' | 'modelli-3d' | 'posta'
/** Le licenze ammesse (B12): tutto il resto il server lo scarta. */
export type Licenza = 'CC0' | 'Pubblico dominio' | 'CC BY 2.5' | 'CC BY 3.0' | 'CC BY 4.0'
/** Un servizio che il centralino sa chiamare: online (in rete) o locale (un programma sul PC, es. Forge). */
export interface Servizio { id: string; nome: string; tipo: 'online' | 'locale'; spine: Spina[]; chiedeChiave: boolean; indirizzo?: string; cerca: boolean }
/** Una chiave custodita nella cassaforte, come la vede chi sta fuori dal server: mai il valore. */
export interface ChiaveCustodita { codice: string; nome: string; cambiata: string; leggibile: boolean; connessione: string | null }
/** Una connessione del registro: chi chiamare, per quali spine (i permessi), con quale chiave, e com'è andata l'ultima volta. */
export interface Connessione {
  codice: string; servizio: string; nome: string; spine: Spina[]; chiave: string | null; indirizzo: string | null
  accesa: boolean; creata: string; ultimoUso: string | null; ultimoEsito: string | null
}
/** Un asset trovato da una spina, con licenza ammessa e credito già scritto. */
export interface RisultatoRicerca {
  id: string; titolo: string; autore: string; licenza: Licenza; urlLicenza: string; fonte: string
  anteprima: string | null; tag: string[]; credito: string; connessione: string; servizio: string
}
/** Quello che risponde una ricerca: i risultati e, per ogni connessione interrogata, com'è andata. */
export interface EsitoRicerca { risultati: RisultatoRicerca[]; fonti: { connessione: string; nome: string; esito: 'ok' | 'errore'; quanti: number; messaggio?: string }[] }
/** Un asset scartato per sempre: le ricerche non lo restituiscono più (servizio + suo codice esterno). */
export interface Scarto { servizio: string; id: string; titolo: string; quando: string }
/** Una riga del registro del centralino: mai valori di chiavi. */
export interface VoceRegistro { quando: string; operazione: string; connessione: string | null; esito: string }

// ---------- anagrafe delle entità (15/12/2026, specs/002-codici-indici-database) ----------
/** I tipi delle entità del mondo: le stesse famiglie delle bolle. */
export type TipoEntita = FamigliaBolla
/** Un'entità del mondo: codice fisso (tipo-àncora, non cambia mai), nome, contenitore nella matrioska dei luoghi. */
export interface Entita { codice: string; tipo: TipoEntita; nome: string; dentro: string | null; creata: string; cambiata: string }

// ---------- nucleo comune dei motori (15/12/2026, specs/003-nucleo-motori) ----------
export type FamigliaMotore = 'simulazione' | 'regole' | 'generazione' | 'resa'
/** Un profilo di un blocco della matrioska: dà tutti i valori sotto il blocco (predefinito = del motore, se no della campagna). */
export interface ProfiloRegole { codice: string; nome: string; blocco: string; valori: Record<string, unknown>; descrizione?: string; predefinito?: boolean }
/** Da dove viene un valore: la base del motore, un profilo scelto, il ritocco della campagna, quello permanente della scheda, quello veloce del tavolo. */
export type OrigineRegola = 'base' | `profilo:${string}` | 'campagna' | 'scheda' | 'tavolo'
/** Un ritocco veloce del tavolo: vale finché il riferimento della sua scadenza non cambia (fine = scena, sessione, giorno…, o mano). */
export interface RitoccoVeloce { codice: string; motore: string; voce: string | null; percorso: string; valore: unknown; fine: string; rif: string; motivo: string; creato: string }
/** Le regole di un motore com'è adesso, con l'origine di ogni valore. */
export interface RegoleMotore {
  motore: string; nome: string; famiglia: FamigliaMotore; voce: string | null
  albero: Record<string, unknown>; valori: Record<string, unknown>; origine: Record<string, OrigineRegola>; base: Record<string, unknown>; etichette: Record<string, string>
  profili: ProfiloRegole[]; scelte: Record<string, string>; ritocchi: Record<string, unknown>; scheda: Record<string, unknown>; veloci: RitoccoVeloce[]
}
/** Un'azione del registro dei motori, annullabile. */
export interface VoceRegistroMotori { numero: number; quando: string; motore: string; voce: string | null; descrizione: string; annullata: string | null }

// ---------- accoglienza dei giocatori (15/12/2026, specs/004-telefoni-al-tavolo) ----------
/** Il profilo di un giocatore, legato al PC del master: codice fisso pf-XXXX. */
export interface ProfiloGiocatore { codice: string; nome: string; email: string | null; presentazione: string; creato: string }
/** Un dispositivo ricordato di un profilo: entra senza riabbinarsi finché nessuno lo toglie. */
/** confermato false = acceduto da un dispositivo mai visto: aspetta il link della mail. */
export interface Dispositivo { codice: string; profilo: string; nome: string; confermato: boolean; creato: string; visto: string }
/** Un invito del master: codice breve, una volta sola, scade in 24 ore. pg null = il PG non c'è ancora. */
export interface Invito { codice: string; campagna: string; pg: string | null; scade: string }
/** Le due vie verso il PC del master: la rete di casa (subito) e il tunnel (se scelto). Il dispositivo prova prima casa. */
export interface Indirizzi { casa: string[]; fuori: string | null }
/** Lo stato della porta d'accoglienza, acceso e spento da Avvia e Termina sessione. */
export interface StatoAccoglienza { aperta: boolean; campagna: string | null; porta: number | null; indirizzi: Indirizzi; tunnel: { scelto: boolean; problema?: string; link?: string }; seduti: number }
/** Un legame profilo → PG nella campagna. */
export interface Partecipante { profilo: string; pg: string | null; creato: string }
/** Un altro profilo come lo vede un giocatore: solo nome e presentazione. */
export interface ProfiloPubblico { codice: string; nome: string; presentazione: string }
/** Gli amici di un profilo e le richieste in sospeso. */
export interface Amici { amici: ProfiloPubblico[]; ricevute: ProfiloPubblico[]; mandate: ProfiloPubblico[] }
/** Una riga del registro delle attività di un profilo. */
export interface AttivitaProfilo { quando: string; cosa: string }
/** La pagina del profilo personale: tutto quello che serve alla pagina, in una risposta. */
export interface PaginaProfilo { profilo: ProfiloGiocatore; dispositivi: Dispositivo[]; partite: { campagna: string; pg: { codice: string; nome: string }[] }[]; amici: Amici; attivita: AttivitaProfilo[] }

// ---------- scheda delle variabili (15/12/2026, specs/006-scheda-variabili) ----------
/** Un asse del vocabolario: le sue parole, le madri delle parole figlie (temporale → pioggia), la parola di base.
 *  fonte «tempo»: lo dà il motore del tempo (stagione, ora), non si scrive a mano. */
export interface Asse { nome: string; parole: string[]; madri: Record<string, string>; base: string | null; fonte: 'tempo' | null }
/** Da dove viene una parola della situazione. */
export type OrigineSituazione = { da: 'qui' } | { da: 'contenitore'; entita: string } | { da: 'tavolo'; entita: string; forzatura: string } | { da: 'base' } | { da: 'tempo' }
/** La situazione risolta di un'entità: per asse parola, intensità (0-100, null = media) e origine. */
export type SituazioneRisolta = Record<string, { parola: string; intensita: number | null; origine: OrigineSituazione }>

// ---------- motore del tempo (15/12/2026, specs/007-motore-tempo) ----------
/** Un momento del mondo come data leggibile, ricavato dai minuti col calendario della campagna. */
export interface DataGioco { minuti: number; anno: number; mese: number; nomeMese: string; giorno: number; ora: number; minuto: number; fascia: string; stagione: string }
/** L'orologio di chi: «mondo» o un PG in differita (un PG senza orologio suo segue il mondo). */
export interface Orologio { chi: string; data: DataGioco; segueMondo: boolean }
/** L'anteprima di un passaggio di tempo: quello che succederà, prima di confermare. */
export interface AnteprimaTempo {
  chi: string[]; da: DataGioco; a: DataGioco; durata: number; testo: string; genere: string; chiedi: boolean
  giorni: number; stagioni: string[]; fasce: { tutte: number; prime: { fascia: string; minuti: number }[] }; ganci: { nome: string; testo: string }[]
}

// ---------- editor del suono (15/12/2026, specs/008-editor-suono) ----------
/** La revisione di un asset nuovo (RV2-RV6): usabile subito, 10 voti e decide la maggioranza, 5 a 5 = pareggio. */
export type StatoRevisione = 'in revisione' | 'pareggio' | 'approvato' | 'bocciato'
export interface Revisione { stato: StatoRevisione; si: number; no: number; motivi: string[] }
/** Il credito di un asset preso fuori (B12): autore, titolo, fonte e licenza; «modificato» se l'abbiamo ritoccato. */
export interface Credito { autore: string; titolo: string; fonte: string; licenza: Licenza; urlLicenza: string; servizio: string; id: string; modificato: boolean }
export type FamigliaStrumento = 'archi' | 'legni' | 'ottoni' | 'percussioni' | 'pizzico' | 'tastiere' | 'voci'
/** Un campione di uno strumento: una nota (numero MIDI, 60 = Do centrale) presa da una libreria esterna. */
/** asset ed esito: il codice nell'anagrafe e l'esito della filiera (RV8), quando la nota ci è passata. */
export interface PezzoStrumento { codice: string; nota: number; nome: string; anteprima: string | null; credito: Credito; revisione: Revisione; asset?: string; filiera?: EsitoPasso }
/** Per ogni nota dell'estensione: campione vero, trasportato da un vicino (al massimo 3 semitoni) o buco. */
export interface NotaCoperta { nota: number; nome: string; stato: 'vero' | 'trasp' | 'buco'; pezzo: string | null; semitoni: number }
/** Una nota del brano di prova: quando parte e quanto dura (secondi), quanto forte (0-1), da quale campione e con quanti semitoni di spostamento. */
export interface NotaProva { nota: number; nome: string; inizio: number; durata: number; forza: number; anteprima: string | null; semitoni: number; parte: string }
/** Il test dello strumento: lo stesso brano universale per tutti, trasportato nell'estensione dello strumento. */
export interface ProvaStrumento { strumento: string; note: NotaProva[]; durata: number; buchi: number }
export interface Strumento { codice: string; nome: string; parole: string; famiglia: FamigliaStrumento; estensione: [number, number]; pezzi: PezzoStrumento[]; copertura: NotaCoperta[] }
export type ColoreMusica = 'rustico' | 'naturale' | 'sacro' | 'arcano' | 'marziale' | 'nobile' | 'cupo'
export type RuoloSpartito = 'melodia' | 'accordi' | 'basso' | 'percussioni' | 'tappeto' | 'contrappunto'
/** Uno spartito (DO2): la sua zona di clima, le sezioni con cadenza ed energia, i ruoli con gli strumenti ammessi. */
export interface Spartito {
  codice: string; nome: string; tonalita: string; tempo: number; metro: string
  clima: { umore: [number, number]; tensione: [number, number]; colori: ColoreMusica[] }
  sezioni: { nome: string; battute: number; cadenza: string; energia: number }[]
  ruoli: { ruolo: RuoloSpartito; strumenti: string[]; soglia: number }[]
}
/** Il clima che i tag votano (DO1): umore −100..100, tensione 0-100, un colore. */
export interface Clima { umore: number; tensione: number; colore: ColoreMusica | null }
export type Manopola = 'pazienza' | 'sensibilita' | 'fantasia' | 'rispetto'
export type ProfiloDirettore = 'discreto' | 'cinematografico' | 'teatrale' | 'mio'
/** Un tag di scena e il suo voto sul clima; «strappo» = cambia subito (inizio scontro, colpo di scena). */
export interface TagScena { nome: string; umore: number; tensione: number; colore: ColoreMusica | null; peso: number; strappo: boolean }
export interface RigaDirettore { battuta: number; cosa: string; perche: string; fatto: boolean }
/** Il direttore d'orchestra: carattere (4 manopole e profilo), cosa ascolta, cosa suona, e il registro col perché. */
export interface Direttore {
  profilo: ProfiloDirettore; manopole: Record<Manopola, number>; dettagli: { nome: string; valore: string }[]
  tag: string[]; clima: Clima; spartito: string | null; sezione: number; battuta: number; dalCambio: number; ripetizioni: number; registro: RigaDirettore[]
}
/** Quanto è precisa un'assegnazione: vince la più precisa (gioco › campagna › tipo › area › scheda › nodo di quest › Mano). */
export type Specificita = 'gioco' | 'campagna' | 'tipo' | 'area' | 'scheda' | 'nodo' | 'mano'
/** Una carta sonora QUANDO · COSA · DOVE · COME, con la distanza in metri (base 6 m). */
export interface CartaSonora { codice: string; quando: string; effetto: string; specificita: Specificita; a: string; volume: number; ciclo: boolean; distanza: number }
/** Un brano registrato per i momenti clou, con attacco e coda per il passaggio graduale. */
export interface Brano {
  codice: string; nome: string; anteprima: string | null; credito: Credito; revisione: Revisione
  tonalita: string; tempo: number; battute: number; attacco: { intensita: number; battute: number }; coda: { intensita: number; battute: number }
}
export interface MomentoClou { codice: string; nome: string; brano: string; specificita: Specificita; a: string; quando: string; subito: boolean }
/** Una fase del passaggio orchestra → brano → orchestra, con l'intensità all'inizio e alla fine. */
export interface FasePassaggio { fase: 'avvicinamento' | 'attacco' | 'brano' | 'rientro'; battute: number; da: number; a: number; spiega: string }
export type StratoSuono = 'orchestra' | 'effetti' | 'momenti'
/** Tutto quello che serve all'editor del suono, in una risposta. */
export interface Suono {
  strumenti: Strumento[]; spartiti: Spartito[]; direttore: Direttore; tagScena: TagScena[]
  carte: CartaSonora[]; brani: Brano[]; momenti: MomentoClou[]
  mixer: Record<StratoSuono, number>; crediti: (Credito & { codice: string; nome: string })[]
}

// ---------- importa asset (Nico 15/12/2026, specs/009-importa-asset) ----------
// Mattone comune a tutti gli editor di asset: stessa filiera, stesso censimento, stessi codici; i passi tecnici
// (l'analisi) li dà ogni libreria. Si costruisce una SCHEDA DI VARIANTE alla volta.
export type LibreriaImporto = 'superfici'
export type PassoImporto = 'fonte' | 'analisi' | 'tag' | 'nome' | 'revisione'
export type EsitoPasso = 'ok' | 'dubbio' | 'no'
/** Quello che un passo ha trovato su un asset: esito e righe da leggere. */
export interface RigaPasso { passo: PassoImporto; esito: EsitoPasso; righe: string[] }
/** La correzione a mano, in percento (100 = com'era): l'originale resta. */
export interface Correzione { luce: number; contrasto: number; saturazione: number }
export interface TagProposto { tag: string; sicurezza: number }
/** Un asset della libreria vecchia che passa dalla filiera dentro una scheda di variante. */
export interface Candidato {
  id: string; nomeVecchio: string; gruppo: string; anteprima: string; dati: Record<string, string | number>
  valori: Record<string, string>; tag: TagProposto[]; nome: string; codice: string | null
  passi: RigaPasso[]; correzione: Correzione; decisione: 'entra' | 'fuori' | null; motivo: string
}
export interface AsseScheda { nome: string; valori: string[] }
/** La scheda di variante: la cosa (es. «Assi di legno»), i suoi assi e le varianti che entrano. */
export interface SchedaVariante { codice: string; nome: string; cartella: string; assi: AsseScheda[]; candidati: Candidato[]; passiFatti: PassoImporto[]; chiusa: boolean }
export interface VoceCensimento { id: string; nome: string; scheda: string; motivo: string }
export interface Importo {
  libreria: LibreriaImporto
  passi: { passo: PassoImporto; nome: string; cosa: string; automatico: boolean }[]
  schede: { codice: string | null; nome: string; candidati: number; stato: 'da fare' | 'in corso' | 'chiusa' }[]
  scheda: SchedaVariante | null; listaTag: string[]; motiviFuori: string[]; censimento: VoceCensimento[]
}

// ---------- anagrafe comune degli asset (Nico 15/12/2026, specs/010-anagrafe-asset) ----------
export interface SchedaLibreria { codice: string; libreria: string; nome: string; cartella: string; assi: AsseScheda[]; creata: string }
/** Un asset di una libreria: codice fisso, dove sta (dal nome dell'export), valori sugli assi, tag, credito, revisione. */
export interface Asset {
  codice: string; libreria: string; scheda: string | null; cartella: string; nome: string; estensione: string
  valori: Record<string, string>; tag: string[]; origine: 'nostro' | 'esterno' | 'vecchio'; fonte: string | null
  credito: Credito | null; revisione: Revisione; creato: string; cambiato: string
}
/** Una nota di chi ascolta e valuta un asset: all'asset intero, o a un punto (secondi dell'audio, battuta della partitura). */
export interface CommentoAsset { numero: number; asset: string; secondi: number | null; battuta: number | null; testo: string; autore: string; quando: string }
/** Un audio da smistare nell'Ingresso audio (brano o effetto), con la scrematura automatica e la decisione di Nico. */
export interface VoceIngresso {
  id: string; idFonte: string; file: string; servizio: string; titolo: string; autore: string; licenza: string; fonte: string; tag: string[]; categoria: string | null
  durata: number | null; lufs: number | null; proposta: 'brano' | 'effetto'; analisi: RigaAnalisi[]; scrematura: string | null
  decisione: { come: 'brano' | 'effetto' | 'scarta'; codice: string | null; motivo: string; quando: string } | null
}
export type VoceIngressoPagina = Omit<VoceIngresso, 'file'> & { tagProposti: Record<'brano' | 'effetto', { tag: string; sicurezza: number }[]> }
export interface IngressoAudio { daAscoltare: VoceIngressoPagina[]; decise: VoceIngressoPagina[]; scremate: VoceIngressoPagina[]; perMotivo: Record<string, number>; faccette: Record<'brano' | 'effetto', Record<string, readonly string[]>> }
export interface VoceCensimentoLibreria { numero: number; libreria: string; scheda: string | null; fonte: string; nome: string; motivo: string; quando: string }
export interface RiepilogoCensimento { voci: VoceCensimentoLibreria[]; perMotivo: Record<string, number>; perScheda: Record<string, number>; entrati: number }

// ---------- analisi tecnica dei suoni (passo 2 della filiera, RV8; specs/011-analisi-audio) ----------
export interface RigaAnalisi { esito: EsitoPasso; testo: string }
/** Quello che l'analizzatore audio misura su un file: numeri e righe con l'esito, pronte per la filiera. */
export interface AnalisiAudio {
  durata: number; campionamento: number; canali: number
  lufs: number | null; picco: number | null; silenzioInizio: number; silenzioFine: number
  clipping: number; saltoCiclo: number | null; esito: EsitoPasso; righe: RigaAnalisi[]
}

// ---------- libreria dei materiali (Nico 15/12/2026, specs/012-libreria-materiali) ----------
/** Cosa cambia un valore rispetto alla base dell'asse. */
export type CambiaMateriale = 'colore' | 'rilievo leggero' | 'rilievo suo' | 'ruvidezza' | 'lucido' | 'strato sopra' | 'misura'
/** I campi del «dove»: le proprietà della forma e del luogo che decidono se una combinazione si può usare. */
export type CampoDove = 'tipo' | 'materiale' | 'tinta' | 'ordine' | 'condizione' | 'ceto' | 'ambiente'
export type Dove = Partial<Record<CampoDove, string[]>>
export interface ValoreMateriale { codice: string; nome: string; base?: boolean; cambia: CambiaMateriale[]; dove: Dove }
export interface AsseMateriale { nome: string; valori: ValoreMateriale[] }
export interface EsclusioneMateriale { se: Record<string, string[]>; con: Record<string, string[]>; perche: string }
/** La scheda di un materiale: com'è (assi e valori), dove si usa, cosa non va insieme, cosa sa fare la ricetta. */
export interface SchedaMateriale {
  codice: string; nome: string; ricetta: string; origine: string
  stile: { mondo: string[]; resa: string[] }
  misura: { verso: string; venatura: string; ripetibile: boolean; note: string }
  dove: Dove; assi: AsseMateriale[]; esclusioni: EsclusioneMateriale[]
  /** per asse, i valori che la ricetta sa già fare con un rilievo suo */
  sa_fare: Record<string, string[]>
}
/** Una combinazione: un valore per asse. Codice fisso fatto dai codici dei valori; il campo d'uso è calcolato. */
export interface CombinazioneMateriale { codice: string; nome: string; valori: Record<string, string>; campo: Dove }
export type EsitoMateriale = 'approvato' | 'rilievo suo' | 'fuori' | 'da rivedere'
export interface DecisioneMateriale { esito: EsitoMateriale; nota: string; quando: string }
/** Il campione di un valore: la base con solo quel valore cambiato, e cosa ha misurato l'analisi. */
export interface CampioneMateriale { valore: string; asse: string; combinazione: string; file: string; rilievo?: number; colore?: number }
export interface ProvaMateriale { errori: string[]; dafare: string[]; avvisi: string[] }
export interface LibreriaMateriale {
  scheda: SchedaMateriale
  combinazioni: { tutte: number; escluse: { nome: string; perche: string }[]; senza_uso: number; valide: number }
  prova: ProvaMateriale
  decisioni: Record<string, DecisioneMateriale>
  campioni: { elenco: CampioneMateriale[]; cotti: string | null }
}
export interface CoperturaMateriale { righe: string; colonne: string; valori_righe: string[]; valori_colonne: string[]; conta: number[][]; celle: number; buchi: number }
export interface SceltaMateriale { combinazione: CombinazioneMateriale; versione: 'A' | 'B' | 'C'; seme: number; tra: number }

// ---------- editor delle zone delle BM unificate (distretto Mappe, cantiere Zona; Nico 16/12/2026) ----------
// Il progetto di una macrozona presa dall'Atlante: zone a maniglie per tipo (una dentro l'altra = sotto-zona) che
// generano da sole natura, strade ed edifici; acque dipingibili; mura con torri e porte; isole delle quest.
/** Un punto della macrozona, in metri (x verso est, y verso sud). */
export type PuntoM = [number, number]
/** Chi ha fatto una cosa: l'Atlante, il Codex (proposta, si rifà), il master (sua, resta), un'isola di quest. */
export type OrigineBM = 'atlante' | 'auto' | 'tuo' | 'isola'
export interface TipoZonaBM { id: string; nome: string; colore: string; abitata: boolean; natura: string | null; sotto: string[]; funzioni: string[] }
/** Una voce delle impostazioni a matrioska di una zona; fonte = 'qui', 'tipo' o il nome della zona madre da cui eredita. */
export interface VoceZonaBM { voce: string; nome: string; valore: number; fonte: string; da: string; a: string }
export interface ZonaBM {
  id: string; nome: string; tipo: string; punti: PuntoM[]; padre: string | null; ceto: string | null; fonteCeto: string
  voci: VoceZonaBM[]; profilo: string; edifici: number; tuoi: number; strade: number; area: number; trama: number | null
}
export interface StradaBM {
  id: string; nome: string | null; tipo: 'maestra' | 'via' | 'vicolo' | 'sentiero' | 'raccordo'; larghezza: number; punti: PuntoM[]
  maniglie: PuntoM[] | null; origine: OrigineBM; zona: string | null; isola: string | null; ponti: PuntoM[][]
}
/** Fiumi, ruscelli e canali sono linee con una larghezza; laghi e stagni sono aree. */
export interface AcquaBM { id: string; nome: string; tipo: 'fiume' | 'ruscello' | 'canale' | 'lago' | 'stagno'; area: boolean; punti: PuntoM[]; maniglie: PuntoM[]; larghezza: number; origine: OrigineBM }
export interface EdificioBM {
  id: string; funzione: string; x: number; y: number; angolo: number; fronte: number; profondita: number; piani: number
  cantina: boolean; sotterranei: number; tetto: string; ceto: string; condizione: string; origine: OrigineBM; zona: string | null; isola: string | null
}
export interface NaturaBM { x: number; y: number; r: number; tipo: string }
export interface TorreBM { x: number; y: number; tipo: string; r: number }
export interface PortaBM { x: number; y: number; angolo: number; larghezza: number; tipo: string; strada: string | null; origine: OrigineBM }
export interface MuroBM {
  id: string; nome: string; materiale: string; punti: PuntoM[]; maniglie: PuntoM[]; chiuso: boolean; spessore: number; altezza: number
  torri: TorreBM[]; porte: PortaBM[]; fossato: PuntoM[] | null; tipoTorri: string; passoTorri: number; origine: OrigineBM; zona: string | null
}
export interface IsolaBM { id: string; preset: string; nome: string; quest: string; x: number; y: number; angolo: number; larghezza: number; profondita: number; innesti: PuntoM[]; nota: string; posata: boolean }
export interface PresetBM { id: string; tipo: 'zona' | 'edificio'; nome: string; riassunto: string }
export interface ProgettoBM {
  macro: { nome: string; larghezza: number; altezza: number }
  tipi: TipoZonaBM[]; funzioni: { id: string; nome: string }[]; tetti: { id: string; colore: string }[]; ceti: string[]; profili: string[]
  materiali: { id: string; nome: string; colore: string }[]; torri: string[]; porte: string[]
  zone: ZonaBM[]; acque: AcquaBM[]; strade: StradaBM[]; edifici: EdificioBM[]; natura: NaturaBM[]; muri: MuroBM[]; isole: IsolaBM[]
  preset: PresetBM[]; annullabili: number
}
/** Una stanza della piantina, in metri dall'angolo in alto a sinistra; «celle» per i corridoi scavati dei sotterranei. */
export interface StanzaBM { indice: number; nome: string; tipo: string; pavimento: string; finestre: boolean; tua: boolean; x: number; y: number; w: number; h: number; celle: PuntoM[] }
/** Un'apertura su un tratto di muro: porta, finestra, varco (passaggio senza porta o muro crollato) o l'ingresso dalla strada. */
export interface AperturaBM { tipo: 'porta' | 'finestra' | 'varco' | 'ingresso'; da: PuntoM; a: PuntoM }
/** Un livello della piantina di un edificio (pianta casuale ripresa dal randomizzatore di ottobre, personalizzabile stanza per stanza).
 *  In metri dall'angolo in alto a sinistra; la strada è in basso. */
export interface PiantaBM {
  edificio: string; livello: string; livelli: string[]; larghezza: number; profondita: number; impronta: { x: number; y: number; w: number; h: number } | null
  stanze: StanzaBM[]; muri: PuntoM[][]; aperture: AperturaBM[]; buchi: PuntoM[]; scala: { x: number; y: number; w: number; h: number } | null; sotto: boolean
  condizione: string; condizioni: string[]; tipiStanza: string[]; pavimenti: { id: string; nome: string; colore: string }[]; riassunto: string
}
