// IL MERCATO SUL BANCO. Due piazze: il villaggio dello scenario (abitanti = le sue persone) e una città di prova venti
// volte più grande, con un listino di prova (solo per il banco, non è il listino di un gioco). Mercato Semplice con le
// scorte accese, così si prova tutto quello che il motore sa fare. A ogni scatto la gente compra e vende con una
// domanda proporzionata alle scorte normali (in media quanto il mercato recupera), legge il mercato come farebbe una
// pagina, e ogni 6 ore si annulla l'ultimo scambio. Le sonde controllano scorte e prezzi nei limiti, che ogni fatto
// «scambio» sia contato una volta sola, che leggere non scriva e che il mercato non resti vuoto.
// Il mercato scrive e legge sul giornale condiviso del giro (passo 6, «tutto insieme»): le sonde contano solo i fatti
// scritti da lui (Giornale.conti('mercato')) e solo gli errori dei suoi ascoltatori.

import { chiama, type Contesto } from '../../../../server/porta.ts'
import type { Merce } from '../../forme/mercato.ts'
import type { Giornale } from '../../motori/giornale/giornale.ts'
import { Mercato, fileDelMercato } from '../../motori/mercato/mercato.ts'
import type { MotoreBanco } from '../motore.ts'
import { dado, figlio, impronta, type Dado } from '../seme.ts'

/** Listino di prova: prezzi in tutte le fasce, gradi di rarità da 0 a 4, una merce che abbonda e una che scarseggia. */
const LISTINO: Merce[] = [
  ['M-01', 'Pane', 0.05, 0, 'cibo'], ['M-02', 'Sacco di grano', 0.5, 0, 'cibo'], ['M-03', 'Corda di canapa', 1, 0, 'attrezzo'],
  ['M-04', 'Torcia', 0.01, 0, 'attrezzo'], ['M-05', 'Coltello', 2, 0, 'arma'], ['M-06', 'Ascia di ferro', 8, 1, 'arma'],
  ['M-07', 'Lanterna', 5, 1, 'attrezzo'], ['M-08', 'Mantello di lana', 3, 0, 'vestito'], ['M-09', 'Spada lunga', 15, 1, 'arma'],
  ['M-10', 'Cotta di maglia', 75, 2, 'armatura'], ['M-11', 'Cavallo da sella', 75, 2, 'animale'], ['M-12', 'Lingotto di ferro', 1, 1, 'metallo'],
  ['M-13', 'Armatura di piastre', 1500, 3, 'armatura'], ['M-14', 'Pozione di cura', 50, 2, 'alchimia'], ['M-15', 'Gemma rara', 5000, 4, 'gioiello'],
  ['M-16', 'Pergamena senza prezzo', null, 0, 'carta'],
].map(([codice, nome, prezzo, grado, categoria]) => ({ codice, nome, prezzo, grado, categoria }) as Merce)

const CHIAVI = ['villaggio', 'citta'] as const

export function motoreMercato(): MotoreBanco {
  let g: Giornale | null = null
  let m: Mercato | null = null
  let ctx: Contesto = { dati: '' }
  let d: Dado = dado(0)
  let persone: string[] = []
  let luoghi: Record<string, string> = {}
  let normali: Record<string, Record<string, number>> = {}
  let scritti: string[] = []
  let annullati = new Set<string>()
  let rifiuti = 0, scrittiTot = 0, letture = 0
  // gli scambi che il mercato deve contare, anche quelli scritti da altri motori sul giornale condiviso
  let attesi = 0, attesiTolti = 0
  let smettiConta: (() => void) | null = null
  let salite: string | null = null
  let lettura: string | null = null
  let scattoN = 0, adesso = 0
  const mer = () => { if (!m) throw new Error('Mercato non preparato'); return m }
  const chiave = (luogo: string) => CHIAVI.find((k) => luoghi[k] === luogo) ?? luogo

  return {
    id: 'mercato', nome: 'Mercato',
    prepara(c, mondo, seme) {
      m?.chiudi(); smettiConta?.()
      ctx = c
      if (!mondo.giornale) throw new Error('Il mercato legge il giornale condiviso del giro (mondo.giornale)')
      g = mondo.giornale
      // chi conta si iscrive prima del mercato: vede ogni scambio che il mercato potrà mettere in una piazza
      attesi = attesiTolti = 0
      const suo = (f: { dove: string | null; dati: Record<string, unknown> }) => !!f.dove && LISTINO.some((x) => x.codice === f.dati.merce) && Math.round(Number(f.dati.quantita) || 0) !== 0
      const contati = new Set<string>()
      smettiConta = g.ascolta('banco-mercato-conta', ['scambio'], (f, cosa) => {
        if (cosa === 'scritto' && suo(f)) { attesi++; contati.add(f.codice) }
        else if (cosa === 'annullato' && contati.has(f.codice)) attesiTolti++
      })
      m = new Mercato(c, mondo.campagna, g, fileDelMercato(c.dati, mondo.campagna))
      d = dado(figlio(seme, 'compravendite'))
      persone = mondo.persone.map((p) => p.chiave)
      scritti = []; annullati = new Set(); rifiuti = scrittiTot = letture = 0; salite = lettura = null; scattoN = adesso = 0
      const citta = chiama<{ codice: string }>(c, 'entita.crea', { campagna: mondo.campagna, tipo: 'luogo', nome: 'città di prova' }).codice
      luoghi = { villaggio: mondo.luogo, citta }
      m.listino(LISTINO)
      m.piazza(mondo.luogo, { abitanti: persone.length, abbonda: ['grano'], scarseggia: ['ferro'] })
      m.piazza(citta, { abitanti: persone.length * 20, abbonda: ['ferro'] })
      chiama(c, 'motore.profilo', { campagna: mondo.campagna, motore: 'mercato', blocco: '', profilo: 'mercato-semplice' })
      chiama(c, 'motore.profilo', { campagna: mondo.campagna, motore: 'scorte', blocco: '', profilo: 'scorte-normali' })
      normali = {}
      for (const k of CHIAVI) {
        normali[k] = {}
        for (const o of m.mercatoDi(luoghi[k], 0).merci) if (o.scorta) normali[k][o.merce] = o.scorta.normale
      }
    },
    scatto(_c, s) {
      const mm = mer()
      scattoN = s.numero
      adesso = s.a
      salite = null
      scritti = []
      const cxs: Record<string, ReturnType<Mercato['contesto']>> = {}
      for (const k of CHIAVI) {
        // regole e piazza lette una volta per luogo e per scatto (solo se serve), come farebbe il Tavolo
        const cx = () => (cxs[k] ??= mm.contesto(luoghi[k]))
        for (const [merce, normale] of Object.entries(normali[k])) {
          // domanda media = il recupero di un giorno (10% del normale), sparsa sui 96 scatti; si vende la metà
          const compra = d.numero() < (normale * 0.1 * (0.5 + d.numero())) / 96
          const vende = !compra && d.numero() < (normale * 0.05) / 96
          if (!compra && !vende) continue
          const n = compra ? 1 + (normale > 50 && d.numero() < 0.3 ? 1 : 0) : -(1 + d.intero(0, 2))
          const chi = [persone[d.intero(0, persone.length - 1)]]
          try {
            const e = mm.scambia({ luogo: luoghi[k], merce, quantita: n, chi, quando: s.a, origine: 'banco' }, cx())
            scritti.push(e.fatto); scrittiTot++
            const prima = compra ? e.prezzoPrima : null, dopo = compra ? e.prezzoDopo : null
            if (prima !== null && dopo !== null && dopo + 1e-9 < prima) salite = `${merce} a ${k}: comprato e il prezzo è sceso (${prima} → ${dopo})`
          } catch (err) {
            if (!(err instanceof Error) || !/non si trova|solo su richiesta|ce ne sono solo/.test(err.message)) throw err
            rifiuti++
          }
        }
      }
      // una pagina che legge il mercato a ogni scatto; ogni ora la prova: una seconda lettura uguale, e leggere non
      // cambia le scorte (il controllo costa quanto la lettura, non serve a ogni scatto)
      const k = CHIAVI[s.numero % 2]
      const prova = s.numero % 4 === 0
      const prima = prova ? impronta(JSON.stringify(mm.scorte(luoghi[k]))) : 0
      const a = JSON.stringify(mm.mercatoDi(luoghi[k], s.a, '', cxs[k]).merci)
      letture++
      lettura = null
      if (prova) {
        const b = JSON.stringify(mm.mercatoDi(luoghi[k], s.a).merci)
        letture++
        lettura = a !== b ? `due letture di fila a ${k} danno risposte diverse` : impronta(JSON.stringify(mm.scorte(luoghi[k]))) !== prima ? `leggere il mercato a ${k} ha cambiato le scorte` : null
      }
      if (s.numero % 24 === 0) {
        const ultimo = mm.giornale.leggi({ generi: ['scambio'], limite: 20 }).find((f) => f.da === 'mercato')
        if (ultimo) { mm.giornale.annulla(ultimo.codice, 'prova dell\'Annulla'); annullati.add(ultimo.codice) }
      }
    },
    // Sonde a cadenza (SCHEDA, «Sonde sul banco»): i controlli leggeri a ogni scatto; scorte e prezzi nei limiti una
    // volta all'ora di gioco (ogni 4 scatti); il conto degli scambi (legge tutto il giornale) e il mercato non vuoto una
    // volta al giorno (ogni 96 scatti). Uno sbaglio si vede al più un giorno dopo, e i conti si sommano: non si perde.
    sonde: () => [
      { id: 'scorte-e-prezzi-nei-limiti', famiglia: 'confini', controlla: () => {
        if (scattoN % 4 !== 0) return null
        for (const r of mer().scorte()) if (!(Number.isFinite(r.q) && r.q >= 0)) return `scorta di ${r.merce} a ${chiave(r.luogo)}: ${r.q}`
        for (const k of CHIAVI) {
          const cx = mer().contesto(luoghi[k])
          for (const merce of Object.keys(normali[k])) {
            const f = mer().offerta(luoghi[k], merce, adesso, cx).scorta?.fattore ?? 1
            if (f < 0.5 - 1e-9 || f > 2 + 1e-9) return `fattore di prezzo di ${merce} a ${k}: ${f}`
          }
        }
        return null
      } },
      { id: 'scambi-contati-una-volta', famiglia: 'conservazione', controlla: () => {
        if (scattoN % 96 !== 0) return null // conta tutto il giornale: i conti si sommano, basta una volta al giorno
        const c = mer().conti()
        if (c.scambi !== attesi) return `scambi da contare ${attesi} (${scrittiTot} suoi), visti dal mercato ${c.scambi}`
        if (c.tolti !== attesiTolti) return `scambi annullati ${attesiTolti}, tolti dal mercato ${c.tolti}`
        if (c.annotati) return `${c.annotati} scambi solo annotati con le scorte accese`
        const gc = mer().giornale.conti('mercato')
        if (gc.fatti !== scrittiTot || gc.annullati !== annullati.size) return `sul giornale ${gc.fatti} fatti del mercato (${gc.annullati} annullati), scritti ${scrittiTot} (${annullati.size})`
        return null
      } },
      { id: 'comprare-alza-il-prezzo', famiglia: 'coerenza', controlla: () => salite },
      { id: 'leggere-non-scrive', famiglia: 'coerenza', controlla: () => lettura },
      { id: 'mercato-non-vuoto', famiglia: 'derive', controlla: () => {
        if (scattoN < 96 * 3 || scattoN % 96 !== 0) return null
        const cx = Object.fromEntries(CHIAVI.map((k) => [k, mer().contesto(luoghi[k])]))
        const grandi = CHIAVI.flatMap((k) => Object.entries(normali[k]).filter(([, n]) => n >= 5).map(([merce]) => [k, merce]))
        const vuoti = grandi.filter(([k, merce]) => (mer().offerta(luoghi[k], merce, adesso, cx[k]).scorta?.scorta ?? 0) < 1)
        return grandi.length && vuoti.length / grandi.length > 0.5 ? `${vuoti.length} merci su ${grandi.length} esaurite dopo ${Math.floor(scattoN / 96)} giorni` : null
      } },
      { id: 'ascoltatori', famiglia: 'isolamento', controlla: () => {
        const e = mer().giornale.errori().filter((x) => x.chi.startsWith('mercato'))
        return e.length ? `${e.length} errori degli ascoltatori, il primo: ${e[0].chi} su ${e[0].fatto}: ${e[0].errore}` : null
      } },
    ],
    stato() {
      // i codici dei luoghi sono casuali: si ordina per chiave fissa
      const righe = mer().scorte().map((r) => `${chiave(r.luogo)}:${r.merce}:${r.q.toFixed(6)}:${r.dal}`).sort().join('|')
      const c = mer().conti()
      return `${c.scambi}/${c.applicati}/${c.tolti}/${rifiuti}/${impronta(righe).toString(16)}`
    },
    distribuzioni() {
      const fasce: Record<string, number> = { vuoto: 0, basso: 0, pieno: 0, oltre: 0 }
      for (const k of CHIAVI) for (const merce of Object.keys(normali[k])) {
        const r = mer().offerta(luoghi[k], merce, adesso).scorta?.rapporto ?? 1
        fasce[r < 0.33 ? 'vuoto' : r < 1 ? 'basso' : r <= 1.0001 ? 'pieno' : 'oltre']++
      }
      const c = mer().conti()
      return { scorte: fasce, mercato: { scambi: c.scambi, tolti: c.tolti, rifiuti, letture } }
    },
    fine() { m?.chiudi(); smettiConta?.(); smettiConta = null; m = null; g = null }, // il giornale condiviso lo chiude gira()
  }
}
