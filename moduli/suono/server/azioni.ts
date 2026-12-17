// Le azioni del modulo Suono. Tutte cominciano con «suono.».
import { registraAzione } from './catalogo.ts'
import { battute, imposta, libreria, moods, riparti } from './vivo.ts'

type D = Record<string, unknown>
const d = (x: unknown): D => (x && typeof x === 'object' ? x as D : {})
const area = 'Suono'

registraAzione({ nome: 'suono.vivo.strumenti', area, descrizione: 'Gli strumenti della libreria sul PC (SFZ + indice), con tipo, numero di note e credito.', esegui: (ctx) => libreria(ctx).voci })
registraAzione({ nome: 'suono.vivo.mood', area, descrizione: 'I mood che il master può scegliere, con la loro tensione di base, e gli strumenti che la libreria non ha ancora.', esegui: () => moods() })
registraAzione({ nome: 'suono.vivo.imposta', area, descrizione: 'Chiede un mood (e la tensione 0-100, se data). modo «graduale» (di base): la regia lo porta dentro la musica a piccoli passi, ponte a fine sezione; modo «netto»: sigla fissa alla battuta dopo e brano nuovo subito.', esegui: (ctx, x) => imposta(ctx, d(x)) })
registraAzione({ nome: 'suono.vivo.battute', area, descrizione: "Le prossime battute scritte dall'improvvisatore (1-8), con gli strumenti che servono e il perché delle scelte.", esegui: (ctx, x) => battute(ctx, d(x)) })
registraAzione({ nome: 'suono.vivo.riparti', area, descrizione: "Ricomincia l'improvvisazione da capo.", esegui: (ctx) => riparti(ctx) })

export { catalogo, esegui, Errore, type Contesto } from './catalogo.ts'
