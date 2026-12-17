// LA CRESCITA DEI PNG SUL BANCO. Il villaggio dello scenario nasce nel motore (partenza automatica dal popolamento,
// dall'età e dal mestiere), quattro PG salgono di livello col tempo, e una sessione a settimana (quattro ore di gioco)
// il tavolo di prova scrive sul giornale scene, ruoli nei nodi, uno scontro e a volte una fuga con un cast di PNG. Un master di prova ogni giorno apre le
// icone e conferma o scarta gli scatti pronti, ogni tanto annulla un'azione o un fatto. Le sonde controllano che i PE
// tornino con il registro, che nessuno superi il tetto, che età e Anziano vadano d'accordo e che niente si rompa in
// silenzio negli ascoltatori del giornale.

import type { FattoNuovo } from '../../forme/fatti.ts'
import type { Giornale } from '../../motori/giornale/giornale.ts'
import { Crescita, fileDellaCrescita, regoleDallaPorta, type PgGruppo } from '../../motori/crescita/crescita.ts'
import { GRADINI } from '../../motori/crescita/regole.ts'
import type { MotoreBanco } from '../motore.ts'
import { dado, figlio, impronta, type Dado } from '../seme.ts'

/** Le soglie dei PE del pacchetto di prova (D&D 5e 2014): nel core le dà il pacchetto del gioco, non il motore. */
export const SOGLIE_DI_PROVA = [0, 300, 900, 2700, 6500, 14000, 23000, 34000, 48000, 64000, 85000, 100000, 120000, 140000, 165000, 195000, 225000, 265000, 305000, 355000]
const GIORNO = 1440
const RICCHI = new Set(['mercante', 'sacerdote', 'oste'])
const POVERI = new Set(['bracciante', 'servo'])
/** Quanto pesa ogni gradino nella stima di prova verso i PG (pochi ostili, molti neutrali). */
const PESI_GRADINI = [2, 6, 8, 12, 40, 14, 10, 6, 2]

export function motoreCrescita(): MotoreBanco {
  let c: Crescita | null = null
  let g: Giornale | null = null
  let d: Dado = dado(0)
  let seme = 0
  let persone: string[] = []
  let cast: string[] = []
  let nodi: string[] = []
  let toccati: string[] = []
  let sessioni = 0
  let giorno = false
  const pg: PgGruppo[] = []
  const attivita: Record<string, number> = {}
  const piu = (k: string, n = 1) => { attivita[k] = (attivita[k] ?? 0) + n }
  const motore = () => { if (!c || !g) throw new Error('Crescita non preparata'); return { c, g } }

  return {
    id: 'crescita', nome: 'Crescita dei PNG',
    prepara(ctx, mondo, s) {
      c?.chiudi()
      if (!mondo.giornale) throw new Error('La crescita legge il giornale condiviso del giro (mondo.giornale)')
      seme = s
      d = dado(figlio(s, 'tavolo'))
      for (const k of Object.keys(attivita)) delete attivita[k]
      sessioni = 0
      pg.length = 0
      for (let i = 1; i <= 4; i++) pg.push({ codice: `PG-${i}`, livello: 3, presente: true })
      // il giornale condiviso del giro (passo 6): ci scrivono anche il paese e gli altri motori
      g = mondo.giornale
      const voce = new Map(mondo.persone.map((p) => [p.chiave, p.codice]))
      c = new Crescita({
        file: fileDellaCrescita(ctx.dati, mondo.campagna), giornale: g, soglie: SOGLIE_DI_PROVA, seme: s,
        regole: regoleDallaPorta(ctx, mondo.campagna, (k) => voce.get(k)),
        gruppo: () => pg,
        stima: (png, verso) => dado(figlio(s, `stima/${png}/${verso}`)).scegli(GRADINI, PESI_GRADINI),
      })
      persone = mondo.persone.map((p) => p.chiave)
      c.nasce(mondo.persone.map((p) => {
        const x = dado(figlio(s, `nascita/${p.chiave}`))
        const tratti = [x.numero() < 0.05 ? 'ambizioso' : '', x.numero() < 0.05 ? 'appagato' : ''].filter(Boolean)
        return {
          codice: p.chiave, eta: p.eta, livello: x.scegli([1, 2, 3, 4], [60, 25, 10, 5]), abitantiLuogo: mondo.ricetta.abitanti,
          ceto: RICCHI.has(p.mestiere) ? 'ricco' as const : POVERI.has(p.mestiere) ? 'povero' as const : 'medio' as const,
          talento: x.numero() < 0.05, tratti,
        }
      }), 0)
      // il cast che i PG incontrano: un PNG ogni dieci (almeno cinque)
      cast = persone.filter((_, i) => i % 10 === 0).slice(0, Math.max(5, Math.ceil(persone.length / 10)))
      // scatti scritti dal master: storia (nodi), cadenza (botteghe migliorate), rivali che seguono il gruppo
      nodi = []
      for (const [i, p] of persone.entries()) {
        const x = dado(figlio(s, `scatti/${p}`)).numero()
        if (x < 0.02) { const nodo = `N-${i}`; nodi.push(nodo); c.scriviScatto({ chi: [p], cosa: { grado: 'comprimario', livelli: 1 }, quando: { fatto: { genere: 'nodo', dati: { nodo } } }, nome: `Nodo ${nodo}` }, 0) }
        else if (x < 0.05) c.scriviScatto({ chi: [p], cosa: { fascia: 5 }, tetto: 8, quando: { ogniGiorni: 30 }, nome: 'Bottega migliorata' }, 0)
        else if (x < 0.06) c.scriviScatto({ chi: [p], cosa: { livelli: 1 }, quando: { livelloGruppo: { misura: 'medio', almeno: 5 } }, nome: 'Rivale alla pari' }, 0)
      }
    },
    scatto(_ctx, sc) {
      const { c: cc, g: gg } = motore()
      // i PG salgono di un livello ogni 20 giorni, fino al 20
      for (const p of pg) p.livello = Math.min(20, 3 + Math.floor(sc.a / (20 * GIORNO)))
      const scegli = (n: number) => { const via = new Set<string>(); for (let i = 0; i < n * 3 && via.size < n; i++) via.add(cast[d.intero(0, cast.length - 1)]); return [...via] }
      const fatti: FattoNuovo[] = []
      const tavolo = (genere: string, chi: string[], dati: Record<string, string> = {}) => fatti.push({ genere, chi, a: pg.map((p) => p.codice), quando: sc.a, origine: 'banco', da: 'crescita', dati })
      // la sessione: il settimo giorno di ogni settimana, dalle 18 alle 22 (16 scatti)
      const ora = sc.da % (7 * GIORNO) - 6 * GIORNO - 18 * 60
      const passo = ora >= 0 && ora < 4 * 60 ? ora / 15 : -1
      if (passo >= 0) {
        tavolo('scena', scegli(d.intero(1, 3)))
        if (passo % 4 === 3) tavolo('ruolo-nodo', scegli(1))
        if (passo === 8) { tavolo('scontro-sopravvissuto', scegli(2)); if (d.numero() < 0.5) tavolo(d.numero() < 0.5 ? 'costretto-fuga' : 'sconfitto-vivo', scegli(1)) }
        if (passo === 12 && nodi.length) tavolo('nodo', ['PG-1'], { nodo: nodi[d.intero(0, nodi.length - 1)] })
        sessioni += passo === 0 ? 1 : 0
      }
      const scritti = fatti.length ? gg.scriviTanti(fatti) : []
      piu('fattiTavolo', scritti.length)
      cc.alTempo(sc.da, sc.a)
      // il master di prova: ogni giorno apre le icone, conferma quattro su cinque e scarta il resto
      if (sc.numero % 96 === 0) {
        for (const png of Object.keys(cc.contaPronti())) {
          if (d.numero() < 0.8) { cc.conferma({ png }, sc.a); piu('confermati') } else { piu('scartati', cc.scarta({ png })) }
        }
      }
      // ogni sei giorni annulla l'ultima azione; ogni dieci un fatto della scena (il tavolo ha sbagliato)
      if (sc.numero % (96 * 6) === 0) { const [r] = cc.registro({ limite: 1 }); if (r && !r.annullata) { cc.annulla(r.numero, 'prova del banco'); piu('annullati') } }
      if (scritti.length && passo === 15 && d.numero() < 0.3) { gg.annulla(scritti[0].codice, 'prova del banco'); piu('fattiAnnullati') }
      giorno = sc.numero % 96 === 0
      toccati = [...new Set(cc.registro({ limite: 5 }).flatMap((r) => r.chi)), persone[d.intero(0, persone.length - 1)]]
    },
    sonde: () => [
      // i conti del registro si rifanno una volta al giorno: rileggere tutto il registro a ogni scatto costa più del motore
      { id: 'pe-col-registro', famiglia: 'conservazione', controlla: () => {
        if (!giorno) return null
        const k = motore().c.conti()
        return k.pe === k.pe0 + k.registro ? null : `PE ${k.pe}, partenza ${k.pe0} + registro ${k.registro}`
      } },
      // sul giornale condiviso si contano solo i fatti firmati «crescita»: quelli del tavolo di prova più quelli del motore
      { id: 'fatti-firmati', famiglia: 'conservazione', controlla: () => {
        if (!giorno) return null
        const { c: cc, g: gg } = motore()
        const delMotore = (cc.db.prepare("SELECT scritti FROM registro WHERE scritti <> ''").all() as { scritti: string }[])
          .reduce((n, r) => n + r.scritti.split(',').length, 0)
        const k = gg.conti('crescita')
        const attesi = (attivita.fattiTavolo ?? 0) + delMotore
        return k.fatti === attesi ? null : `il giornale ha ${k.fatti} fatti della crescita, attesi ${attesi} (tavolo ${attivita.fattiTavolo ?? 0}, motore ${delMotore})`
      } },
      { id: 'tetti', famiglia: 'confini', controlla: () => {
        for (const p of toccati) { const s = motore().c.stato(p); if (s?.sopraTetto) return `${p} al livello ${s.livello} oltre il tetto ${s.tetto} (+${s.oltre})` }
        return null
      } },
      { id: 'eta-anziano', famiglia: 'coerenza', controlla: () => {
        for (const p of toccati) {
          const s = motore().c.stato(p)
          if (s && (s.eta >= s.mezzaEta) !== s.tag.some((t) => t.tag === 'anziano')) return `${p}: ${s.eta} anni, mezza età ${s.mezzaEta}, Anziano ${s.tag.some((t) => t.tag === 'anziano') ? 'sì' : 'no'}`
        }
        return null
      } },
      { id: 'ascoltatori', famiglia: 'isolamento', controlla: () => {
        // solo gli errori dei nostri ascoltatori: quelli degli altri motori li controllano le loro sonde
        const e = motore().g.errori().filter((x) => x.chi === 'crescita')
        return e.length ? `${e.length} errori nel giornale, il primo: ${e[0].chi} su ${e[0].fatto}: ${e[0].errore}` : null
      } },
    ],
    stato() {
      const { c: cc } = motore()
      const png = cc.db.prepare('SELECT codice, grado, pe, eta, oltre FROM png ORDER BY codice').all() as Record<string, unknown>[]
      const tag = cc.db.prepare('SELECT png, tag, su, valore, scade, spento FROM tag ORDER BY png, tag, su').all() as Record<string, unknown>[]
      const k = cc.conti()
      return `${k.png}/${k.pe}/${k.righe}/${k.annullate}/${impronta(JSON.stringify([png, tag, cc.contaPronti()])).toString(16)}`
    },
    distribuzioni() {
      const { c: cc } = motore()
      const x = cc.distribuzioni()
      const k = cc.conti()
      const icone = Object.values(cc.contaPronti())
      return { gradi: x.gradi, livelli: x.livelli, tag: x.tag, attivita: { ...attivita, sessioni, righe: k.righe, inAttesa: icone.reduce((a, b) => a + b, 0), pngConIcona: icone.length } }
    },
    fine() { c?.chiudi(); c = g = null; void seme },
  }
}
