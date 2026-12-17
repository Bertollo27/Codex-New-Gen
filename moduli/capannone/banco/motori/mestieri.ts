// I MESTIERI SUL BANCO. Lo scenario dà a ogni persona un mestiere; qui il primo PNG ogni cento diventa un PG (lavora
// come i PNG ma impara sempre), uno su dieci è reclutato, i gradi di partenza e il grado primario vengono dal seme. Ogni
// sera alle 18 tutti scrivono il loro fatto «lavoro» (otto ore, qualità e difficoltà dal seme, a volte col mentore); ogni
// mercante compra e vende (sconti, guadagni, merce rara); ogni giorno due PNG prendono un premio fisso da un evento; ogni 6 ore si annulla un lavoro; ogni giorno il master ritocca
// un mestiere a mano; ogni domenica conferma tutte le crescite pronte. Le sonde controllano gradi nei limiti e tetti,
// che ogni punto dato sia contato una volta, che il grado scritto sul giornale sia quello vero e che l'Annulla tolga.
// Il banco dei mestieri scrive sul giornale condiviso del giro (mondo.giornale, passo 6 «tutto insieme»): firma i suoi
// fatti «banco-mestieri» e le sonde contano solo quelli (Giornale.conti(da)) e gli errori dei suoi ascoltatori.

import { chiama } from '../../../../server/porta.ts'
import type { FattoNuovo } from '../../forme/fatti.ts'
import type { MestiereCatalogo, PersonaMestieri } from '../../forme/mestieri.ts'
import type { Giornale } from '../../motori/giornale/giornale.ts'
import { GRADO, GRADO_MAX, LAVORO, Mestieri, SCAMBIO, fileDeiMestieri, iscriviMestieri } from '../../motori/mestieri/mestieri.ts'
import type { MotoreBanco } from '../motore.ts'
import { dado, figlio, impronta, type Dado } from '../seme.ts'

/** Catalogo di prova coi mestieri dello scenario (solo banco, non è il catalogo di un gioco). */
const CATALOGO: MestiereCatalogo[] = ['contadino', 'artigiano', 'mercante', 'servo', 'guardia', 'oste', 'sacerdote', 'pescatore', 'bracciante']
  .map((id) => ({ id, nome: id[0].toUpperCase() + id.slice(1), specialita: [{ id: `${id}-esperto`, nome: 'Esperto', daGrado: 2 }] }))
const PRIMARI = ['dormiente', 'comprimario', 'importante', 'principale'], QUOTE_PRIMARI = [60, 30, 8, 2]
const QUOTE_GRADI = [40, 35, 20, 5, 0]
const TETTI: Record<string, number> = { dormiente: -1, comprimario: 2, importante: 3, principale: 4 }
const ORA = 60, GIORNO = 1440
const FIRMA = 'banco-mestieri'
// merci del listino di prova del banco del mercato (codice, prezzo pieno, grado di rarità): uno scambio deve nominare
// una merce che il mercato conosce, quando i due motori girano insieme
const MERCI: readonly (readonly [string, number, number])[] = [['M-02', 0.5, 0], ['M-05', 2, 0], ['M-06', 8, 1], ['M-09', 15, 1], ['M-10', 75, 2], ['M-14', 50, 2], ['M-13', 1500, 3], ['M-15', 5000, 4]]
const PESI_MERCI = [30, 20, 15, 12, 8, 7, 5, 3]
const MIEI = new Set(['mestieri', FIRMA])

export function motoreMestieri(): MotoreBanco {
  let g: Giornale | null = null
  let m: Mestieri | null = null
  let d: Dado = dado(0)
  let persone: PersonaMestieri[] = []
  let scambi = 0, annullati = 0, lavori = 0, premi = 0, ritocchi = 0, confermati = 0
  let ultimoGrado = new Map<string, number>() // persona|mestiere → grado dell'ultimo fatto «mestiere-grado»
  let toccati = new Set<string>()
  // le sonde pesanti (scorrono tutta la tabella) girano una volta all'ora e dopo la sera, non a ogni scatto (dirigente 17/12)
  let pesante = true, serale = true // serale: i controlli sul giornale intero e sulle somme, una volta al giorno
  let adesso = 0
  let luogo = ''
  const mes = () => { if (!m) throw new Error('Mestieri non preparati'); return m }
  const aCaso = () => persone[d.intero(0, persone.length - 1)]

  return {
    id: 'mestieri', nome: 'Mestieri (professioni)',
    prepara(ctx, mondo, seme) {
      m?.chiudi()
      if (!mondo.giornale) throw new Error('I mestieri scrivono sul giornale condiviso del giro (mondo.giornale)')
      iscriviMestieri()
      const valori = chiama<{ valori: Record<string, unknown> }>(ctx, 'motore.regole', { campagna: mondo.campagna, motore: 'mestieri' }).valori
      g = mondo.giornale
      luogo = mondo.luogo
      m = new Mestieri({ file: fileDeiMestieri(ctx.dati, mondo.campagna), giornale: g, catalogo: CATALOGO, regole: () => valori })
      d = dado(figlio(seme, 'lavori'))
      scambi = annullati = lavori = premi = ritocchi = confermati = 0; adesso = 0
      ultimoGrado = new Map(); toccati = new Set()
      g.ascolta(FIRMA, [GRADO], (f, cosa) => {
        if (cosa !== 'scritto') return
        const k = `${f.chi[0]}|${String(f.dati.mestiere)}`
        ultimoGrado.set(k, Number(f.dati.grado)); toccati.add(k)
      })
      persone = mondo.persone.map((p, i) => {
        const x = dado(figlio(seme, `mestiere/${p.chiave}`))
        const pg = i % 100 === 0
        const primario = pg ? undefined : x.scegli(PRIMARI, QUOTE_PRIMARI)
        const grado = Math.min(x.scegli([0, 1, 2, 3, 4], QUOTE_GRADI), primario ? Math.max(0, TETTI[primario]) : GRADO_MAX)
        return {
          codice: p.chiave, tipo: pg ? 'pg' as const : 'png' as const, reclutato: !pg && x.numero() < 0.1, gradoPrimario: primario,
          tag: x.numero() < 0.05 ? [`talento:${p.mestiere}`] : [], mestieri: [{ mestiere: p.mestiere, grado, principale: true }],
        }
      })
      m.nasce(persone)
    },
    scatto(_ctx, s) {
      const mm = mes(), gg = g!
      adesso = s.a
      if (pesante) toccati = new Set() // i toccati si accumulano fino al prossimo controllo pesante
      const sera = Math.floor(s.a / GIORNO) * GIORNO + 18 * ORA
      const eSera = s.da < sera && s.a >= sera
      pesante = eSera || s.numero % 4 === 0
      serale = eSera
      if (eSera) {
        // la sera: un fatto «lavoro» a testa, tutti in una scrittura sola
        const nuovi: FattoNuovo[] = persone.map((p) => {
          const mestiere = p.mestieri[0].mestiere
          const grado = mm.grado(p.codice, mestiere)
          const dati: Record<string, number | string> = { mestiere, ore: 8, qualita: d.intero(10, 100), difficolta: Math.max(0, Math.min(4, grado + d.intero(-1, 1))) }
          if (d.numero() < 0.05) dati.mentore = aCaso().codice
          return { genere: LAVORO, chi: [p.codice], quando: s.a, origine: 'banco', da: FIRMA, dati }
        })
        // i mercanti commerciano: una vendita (guadagno o perdita, a volte merce rara) e un acquisto (sconto strappato).
        // Formato unico del fatto «scambio», quello della SCHEDA del mercato: dove, merce del listino di prova, quantita,
        // totale, listino, rarita (e costo, guadagno, pezziPropri in vendita)
        for (const p of persone) {
          if (p.mestieri[0].mestiere !== 'mercante') continue
          const [mv, pv, rv] = d.scegli(MERCI, PESI_MERCI), [ma, pa, ra] = d.scegli(MERCI, PESI_MERCI)
          const costo = Math.round(pv * (0.6 + d.numero() * 0.4) * 100) / 100
          const totale = Math.round(pv * (0.5 + d.numero() * 0.6) * 100) / 100, guadagno = Math.round((totale - costo) * 100) / 100
          const acquisto = Math.round(pa * (0.7 + d.numero() * 0.4) * 100) / 100
          nuovi.push({ genere: SCAMBIO, chi: [p.codice], dove: luogo, quando: s.a, origine: 'banco', da: FIRMA, dati: { merce: mv, quantita: -1, totale, listino: pv, rarita: rv, costo, guadagno, pezziPropri: 1 } })
          nuovi.push({ genere: SCAMBIO, chi: [p.codice], dove: luogo, quando: s.a, origine: 'banco', da: FIRMA, dati: { merce: ma, quantita: 1, totale: acquisto, listino: pa, rarita: ra } })
          scambi += 2
        }
        gg.scriviTanti(nuovi)
        lavori += persone.length
        for (let i = 0; i < 2; i++) {
          const p = aCaso()
          mm.lavora([p.codice], { mestiere: p.mestieri[0].mestiere, xp: 100 }, s.a, { origine: 'banco', da: FIRMA })
          premi++
        }
        const r = aCaso()
        mm.ritocca(r.codice, r.mestieri[0].mestiere, { grado: d.intero(0, 3) }, s.a)
        ritocchi++
        // il master conferma ogni sera le crescite pronte (prima una volta la settimana: un picco ogni 7 giorni)
        confermati += mm.conferma(mm.pronti().map((x) => x.id), s.a)
      }
      if (s.numero % 24 === 0) {
        const ultimo = gg.leggi({ generi: [LAVORO], limite: 50 }).find((f) => f.da === FIRMA)
        if (ultimo) { gg.annulla(ultimo.codice, 'prova dell\'Annulla'); annullati++ }
      }
      mm.alTempo(s.da, s.a)
    },
    sonde: () => [
      { id: 'gradi-e-tetti', famiglia: 'confini', controlla: () => {
        if (!pesante) return null
        const tutte = mes().tutte()
        const righe = new Map(tutte.map((r) => [`${r.persona}|${r.mestiere}`, r]))
        const partenze = new Map(persone.map((p) => [p.codice, p.mestieri[0].grado]))
        for (const r of tutte) {
          if (r.xp < 0 || r.grado < 0 || r.grado > GRADO_MAX) return `${r.persona} ${r.mestiere}: esperienza ${r.xp}, grado ${r.grado}`
        }
        for (const k of toccati) {
          const [persona, mestiere] = k.split('|')
          const t = mes().tetto(persona, mestiere)
          const r = righe.get(k)!
          const partenza = partenze.get(persona) ?? 0
          if (t !== undefined && !r.mano && r.grado > Math.max(t, partenza)) return `${persona} ${mestiere}: grado ${r.grado} oltre il tetto ${t}`
        }
        return null
      } },
      { id: 'punti-contati-una-volta', famiglia: 'conservazione', controlla: () => {
        if (!serale) return null
        const s = mes().somme()
        return s.guadagni === s.dati ? null : `guadagni ${s.guadagni}, contributi dati ${s.dati}`
      } },
      { id: 'grado-sul-giornale', famiglia: 'coerenza', controlla: () => {
        if (!pesante) return null
        for (const k of toccati) {
          const [persona, mestiere] = k.split('|')
          const vero = mes().grado(persona, mestiere)
          if (ultimoGrado.get(k) !== vero) return `${persona} ${mestiere}: sul giornale ${ultimoGrado.get(k)}, nel motore ${vero}`
        }
        return null
      } },
      { id: 'annulla-toglie', famiglia: 'coerenza', controlla: () => {
        if (!serale) return null
        const c = mes().conti()
        if (annullati && c.tolti + c.scartati === 0) return `${annullati} lavori annullati e niente tolto`
        const miei = g!.conti(FIRMA).annullati
        return miei === annullati ? null : `annullati ${annullati}, sul giornale col mio nome ${miei}`
      } },
      { id: 'niente-maestri-in-massa', famiglia: 'derive', controlla: () => {
        if (!pesante) return null
        const tutte = mes().tutte()
        const alti = tutte.filter((r) => r.grado === GRADO_MAX && !r.mano).length
        return tutte.length >= 50 && alti / tutte.length > 0.1 ? `${alti} Gran Maestri su ${tutte.length}` : null
      } },
      { id: 'ascoltatori', famiglia: 'isolamento', controlla: () => {
        if (!serale) return null
        const e = g!.errori().filter((x) => MIEI.has(x.chi))
        return e.length ? `${e.length} errori degli ascoltatori, il primo: ${e[0].chi} su ${e[0].fatto}: ${e[0].errore}` : null
      } },
    ],
    stato() {
      const righe = mes().tutte().map((r) => `${r.persona}:${r.mestiere}:${r.xp}`).join('|')
      const c = mes().conti()
      return `${g!.conti(FIRMA).fatti}/${c.dati}/${c.pronti}/${c.tolti}/${c.scartati}/${c.gradi}/${impronta(righe).toString(16)}`
    },
    distribuzioni() {
      const gradi: Record<string, number> = {}
      for (const r of mes().tutte()) gradi[r.grado] = (gradi[r.grado] ?? 0) + 1
      const c = mes().conti()
      return { gradi, mestieri: { lavori, scambi, premi, ritocchi, confermati, annullati, pronti: c.pronti, gradiScritti: c.gradi, giorni: Math.floor(adesso / GIORNO) } }
    },
    fine() { m?.chiudi(); m = null; g = null }, // il giornale è del giro: lo chiude gira()
  }
}
