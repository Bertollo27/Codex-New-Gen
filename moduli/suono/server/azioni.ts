// Le azioni del modulo Suono. Tutte cominciano con «suono.».
import { registraAzione } from './catalogo.ts'
import { battute, imposta, moods, riparti, strumenti, usabile } from './vivo.ts'
import { commenta, correggi, elenco, ferma, inizia, scarta, sezione, stato, togliCommento, vota } from './valuta.ts'

type D = Record<string, unknown>
const d = (x: unknown): D => (x && typeof x === 'object' ? x as D : {})
const area = 'Suono'

registraAzione({ nome: 'suono.vivo.strumenti', area, descrizione: 'Gli strumenti della libreria sul PC (SFZ + indice), con tipo, numero di note, credito e se sono usabili.', esegui: (ctx) => strumenti(ctx) })
registraAzione({ nome: 'suono.vivo.usabile', area, descrizione: "Accende o spegne uno strumento per l'improvvisatore (strumento, usabile vero/falso); la scelta resta sul PC.", esegui: (ctx, x) => usabile(ctx, d(x)) })
registraAzione({ nome: 'suono.vivo.mood', area, descrizione: 'I mood che il master può scegliere, con la loro tensione di base, e gli strumenti che la libreria non ha ancora.', esegui: () => moods() })
registraAzione({ nome: 'suono.vivo.imposta', area, descrizione: 'Chiede un mood (e la tensione 0-100, se data). modo «graduale» (di base): la regia lo porta dentro la musica a piccoli passi, ponte a fine sezione; modo «netto»: sigla fissa alla battuta dopo e brano nuovo subito.', esegui: (ctx, x) => imposta(ctx, d(x)) })
registraAzione({ nome: 'suono.vivo.battute', area, descrizione: "Le prossime battute scritte dall'improvvisatore (1-8), con gli strumenti che servono e il perché delle scelte.", esegui: (ctx, x) => battute(ctx, d(x)) })
registraAzione({ nome: 'suono.vivo.riparti', area, descrizione: "Ricomincia l'improvvisazione da capo.", esegui: (ctx) => riparti(ctx) })
registraAzione({ nome: 'suono.gusto.stato', area, descrizione: 'La sezione di valutazione aperta o in attesa del voto, se c\'è.', esegui: () => stato() })
registraAzione({ nome: 'suono.gusto.inizia', area, descrizione: 'Apre una sezione da valutare dalla battuta che il master sta ascoltando (battuta = numero n della battuta).', esegui: (_c, x) => inizia(d(x)) })
registraAzione({ nome: 'suono.gusto.ferma', area, descrizione: 'Chiude la sezione sulla battuta che si sente adesso; poi aspetta il voto.', esegui: (_c, x) => ferma(d(x)) })
registraAzione({ nome: 'suono.gusto.scarta', area, descrizione: 'Butta via la sezione aperta o in attesa del voto.', esegui: () => scarta() })
registraAzione({ nome: 'suono.gusto.sezione', area, descrizione: 'La sezione chiusa per la card del voto: battute con le correzioni, commenti e partitura MusicXML.', esegui: () => sezione() })
registraAzione({ nome: 'suono.gusto.correggi', area, descrizione: "Corregge una nota della sezione chiusa (battuta, nota, midi nuovo o null per toglierla, ripristina per tornare com'era).", esegui: (_c, x) => correggi(d(x)) })
registraAzione({ nome: 'suono.gusto.commenta', area, descrizione: 'Un commento con voto facoltativo a qualunque livello: tutta la sezione, battute (da, a), uno strumento, una nota (battuta + nota).', esegui: (_c, x) => commenta(d(x)) })
registraAzione({ nome: 'suono.gusto.togli', area, descrizione: 'Toglie un commento della sezione chiusa (id).', esegui: (_c, x) => togliCommento(d(x)) })
registraAzione({ nome: 'suono.gusto.vota', area, descrizione: 'Voto 1-10 e nota della sezione chiusa: la salva intera (note, mood, tensione, richieste) per il gusto del compositore.', esegui: (ctx, x) => vota(ctx, d(x)) })
registraAzione({ nome: 'suono.gusto.valutazioni', area, descrizione: 'Le sezioni votate, dalla più recente (quante, di base 50).', esegui: (ctx, x) => elenco(ctx, d(x)) })

export { catalogo, esegui, Errore, type Contesto } from './catalogo.ts'
