// IL GIORNALE SUL BANCO. Il giornale non è un motore, quindi qui un «paese che chiacchiera» lo mette sotto carico come
// faranno i motori veri: a ogni scatto scrive un fatto ogni 20 abitanti (generi e gravità da un catalogo di prova,
// testimoni a caso, qualche segreto), un lettore ascolta e cerca, ogni 6 ore si annulla l'ultimo fatto. Le sonde
// controllano che non si perda niente, che sappia un fatto solo chi deve e che l'Annulla tolga il fatto a tutti.

import { statSync } from 'node:fs'
import type { Fatto, FattoNuovo, Gravita } from '../../forme/fatti.ts'
import { Giornale, MESE, fileDelGiornale } from '../../motori/giornale/giornale.ts'
import type { MotoreBanco } from '../motore.ts'
import { dado, figlio, impronta, type Dado } from '../seme.ts'

/** Catalogo di prova: genere, peso nella scelta, gravità, se è segreto. Solo per il banco, non è un catalogo del gioco. */
const CATALOGO: [string, number, Gravita, boolean][] = [
  ['saluto', 40, 'lieve', false], ['lavoro', 25, 'lieve', false], ['favore', 15, 'serio', false],
  ['offesa', 12, 'serio', false], ['furto', 6, 'serio', true], ['tradimento', 2, 'enorme', true],
]

export function motoreGiornale(): MotoreBanco {
  let g: Giornale | null = null
  let file = ''
  let mio = false
  let d: Dado = dado(0)
  let persone: string[] = []
  let dentro = new Set<string>()
  let scritti = 0, ascoltati = 0, annullatiVisti = 0, annullati = 0, letture = 0, tolti = 0, toltiAnnullati = 0, riassuntoFino = 0
  let ultimi: Fatto[] = []
  let ultimoAnnullato: Fatto | null = null
  const perGenere: Record<string, number> = {}
  const giornale = () => { if (!g) throw new Error('Giornale non preparato'); return g }

  const prendi = (n: number, via: Set<string>) => {
    const scelti: string[] = []
    for (let i = 0; i < n * 3 && scelti.length < n; i++) {
      const p = persone[d.intero(0, persone.length - 1)]
      if (!via.has(p)) { via.add(p); scelti.push(p) }
    }
    return scelti
  }

  return {
    id: 'giornale', nome: 'Giornale dei fatti',
    prepara(ctx, mondo, seme) {
      if (mio) g?.chiudi()
      file = fileDelGiornale(ctx.dati, mondo.campagna)
      // Col giornale condiviso del giro (passo 6) scrive lì, così gli altri motori vedono i suoi fatti
      // nello stesso istante (stessa connessione, stessa `versione`); da solo apre il suo.
      mio = !mondo.giornale
      g = mondo.giornale ?? new Giornale(file)
      d = dado(figlio(seme, 'chiacchiere'))
      persone = mondo.persone.map((p) => p.chiave)
      dentro = new Set(persone)
      scritti = ascoltati = annullatiVisti = annullati = letture = tolti = toltiAnnullati = riassuntoFino = 0
      ultimi = []
      ultimoAnnullato = null
      for (const k of Object.keys(perGenere)) delete perGenere[k]
      g.ascolta('lettore', '*', (f, cosa) => {
        if (f.da !== 'giornale') return
        if (cosa === 'annullato') { annullatiVisti++; return }
        ascoltati++
        perGenere[f.genere] = (perGenere[f.genere] ?? 0) + 1
      })
    },
    scatto(_ctx, s) {
      const gg = giornale()
      const quanti = Math.max(1, Math.round(persone.length / 20))
      const nuovi: FattoNuovo[] = []
      for (let i = 0; i < quanti; i++) {
        const [genere, , gravita, segreto] = d.scegli(CATALOGO, CATALOGO.map((c) => c[1]))
        const usati = new Set<string>()
        const chi = prendi(1, usati), a = prendi(1, usati), testimoni = prendi(d.intero(0, 3), usati)
        nuovi.push({ genere, chi, a, testimoni, gravita, segreto, quando: s.a, origine: 'banco', da: 'giornale', dati: { scatto: s.numero } })
      }
      ultimi = gg.scriviTanti(nuovi)
      scritti += ultimi.length
      const p = persone[d.intero(0, persone.length - 1)]
      gg.leggi({ persona: p, dal: Math.max(0, s.a - 1440), limite: 50 })
      gg.conosciuti(p, 50)
      letture += 2
      // Una volta al giorno si riassumono i fatti lievi sbiaditi da più di un mese (decisione di Nico del 17/12).
      if (s.numero % 96 === 0 && s.a > MESE) {
        riassuntoFino = s.a - MESE
        const t = gg.riassumi(riassuntoFino).giornale
        if (t) { tolti += t.fatti; toltiAnnullati += t.annullati }
      }
      if (s.numero % 24 === 0) { ultimoAnnullato = gg.annulla(ultimi.at(-1)!.codice, 'prova dell\'Annulla'); annullati++ }
    },
    sonde: () => [
      { id: 'niente-perso', famiglia: 'conservazione', controlla: () => {
        // Conta solo i fatti scritti da questo banco: sullo stesso file scrivono anche gli altri motori del giro.
        const c = giornale().conti('giornale')
        if (c.fatti + tolti !== scritti) return `scritti ${scritti}, sul giornale ${c.fatti} e riassunti ${tolti}`
        if (ascoltati !== scritti) return `scritti ${scritti}, ascoltati ${ascoltati}`
        if (c.annullati + toltiAnnullati !== annullati || annullatiVisti !== annullati) return `annullati ${annullati}, sul giornale ${c.annullati}, ascoltati ${annullatiVisti}`
        return null
      } },
      { id: 'chi-sa', famiglia: 'coerenza', controlla: () => {
        const gg = giornale()
        for (const f of ultimi) {
          if (f.annullato || f.codice === ultimoAnnullato?.codice) continue
          for (const p of [...f.chi, ...f.testimoni]) if (!gg.conosce(p, f.codice)) return `${p} non sa ${f.codice} (${f.genere})`
          for (const p of f.a) if (gg.conosce(p, f.codice) === f.segreto) return `${p} ${f.segreto ? 'sa' : 'non sa'} ${f.codice} (${f.genere}${f.segreto ? ', segreto' : ''})`
        }
        if (ultimoAnnullato && ultimoAnnullato.chi.some((p) => gg.conosce(p, ultimoAnnullato!.codice))) return `${ultimoAnnullato.codice} annullato ma ancora conosciuto`
        return null
      } },
      { id: 'sbiaditi-riassunti', famiglia: 'derive', controlla: () => {
        if (!riassuntoFino) return null
        const resta = giornale().leggi({ al: riassuntoFino, annullati: true, limite: 200 }).find((f) => f.gravita === 'lieve' && f.origine !== 'master')
        return resta ? `${resta.codice} è lieve, ha più di un mese e non è stato riassunto` : null
      } },
      { id: 'persone-del-mondo', famiglia: 'confini', controlla: () => {
        for (const f of ultimi) for (const p of [...f.chi, ...f.a, ...f.testimoni]) if (!dentro.has(p)) return `${f.codice} nomina ${p}, che non è nel mondo`
        return null
      } },
      { id: 'ascoltatori', famiglia: 'isolamento', controlla: () => {
        const e = giornale().errori()
        return e.length ? `${e.length} errori degli ascoltatori, il primo: ${e[0].chi} su ${e[0].fatto}: ${e[0].errore}` : null
      } },
    ],
    stato() {
      const gg = giornale()
      const c = gg.conti()
      const coda = gg.leggi({ annullati: true, limite: 200 }).map((f) => `${f.codice}:${f.genere}:${f.chi}>${f.a}:${f.testimoni}:${f.quando}:${f.annullato ? 1 : 0}`).join('|')
      return `${c.fatti}/${c.annullati}/${c.conoscenze}/${impronta(coda).toString(16)}`
    },
    distribuzioni() {
      let kb = 0
      for (const x of [file, `${file}-wal`]) { try { kb += statSync(x).size } catch { /* il file -wal c'è solo a volte */ } }
      return { generi: { ...perGenere }, giornale: { kb: Math.round(kb / 1024), letture, conoscenze: giornale().conti().conoscenze, riassunti: tolti } }
    },
    fine() { if (mio) g?.chiudi(); g = null },
  }
}
