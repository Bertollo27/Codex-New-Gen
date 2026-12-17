// LE RELAZIONI SUL BANCO. Lo scenario dà famiglie e mestieri; qui il motore scrive sul giornale i legami di famiglia,
// qualche alleanza e i tratti di partenza (dal seme), poi a ogni scatto un «paese che vive» scrive fatti del catalogo
// (cortesie, insulti, aiuti, tradimenti…) con testimoni, spesso parenti. Il motore legge le stime come farebbero il
// Tavolo e le condizioni dei nodi. Ogni 6 ore si annulla un fatto, ogni giorno c'è un ritocco veloce del master che
// mezza giornata dopo si chiude. Le sonde controllano scala, somme, che conti solo ciò che si sa, Annulla e tratti.

import { chiama } from '../../../../server/porta.ts'
import type { Fatto, FattoNuovo } from '../../forme/fatti.ts'
import type { Stima } from '../../forme/relazioni.ts'
import { Giornale, fileDelGiornale } from '../../motori/giornale/giornale.ts'
import { GRADINI, Relazioni, gradinoDi, iscriviRelazioni } from '../../motori/relazioni/relazioni.ts'
import type { MotoreBanco } from '../motore.ts'
import { dado, figlio, impronta, type Dado } from '../seme.ts'

/** Quanto spesso succede ogni genere nel paese di prova (solo banco, non è una taratura del gioco). */
const FREQUENZE: Record<string, number> = {
  cortesia: 30, pagamento: 20, dono: 6, 'lavoro-commissione': 10, aiuto: 5, difesa: 2, salvataggio: 1,
  insulto: 12, 'promessa-mancata': 5, imbroglio: 4, minaccia: 3, rissa: 2, tradimento: 0.5, rapina: 0.5,
  'ferimento-grave': 0.3, uccisione: 0.1, 'sconfitto-vivo': 0.3, 'costretto-fuga': 0.3,
}
const SEGRETI = new Set(['imbroglio', 'tradimento', 'rapina'])
const ESTREMI = new Set<string>([GRADINI[0].nome, GRADINI[GRADINI.length - 1].nome])

export function motoreRelazioni(): MotoreBanco {
  let g: Giornale | null = null
  let r: Relazioni | null = null
  let d: Dado = dado(0)
  let persone: string[] = []
  let famigliaDi = new Map<string, string[]>()
  let adesso = 0
  let letti: { da: string; verso: string; s: Stima }[] = []
  let ultimi: Fatto[] = []
  let annullato: Fatto | null = null
  const gradini: Record<string, number> = {}
  let campioni = 0
  let coppia: [string, string] | null = null
  let riassunti = 0
  const rel = () => { if (!r) throw new Error('Relazioni non preparate'); return r }
  const generi = Object.keys(FREQUENZE), pesi = generi.map((x) => FREQUENZE[x])
  const aCaso = () => persone[d.intero(0, persone.length - 1)]

  const leggi = (da: string, verso: string) => {
    const s = rel().stimaVerso(da, verso, adesso)
    letti.push({ da, verso, s })
    if (s.motivi.length) { gradini[s.gradino] = (gradini[s.gradino] ?? 0) + 1; campioni++ }
  }

  return {
    id: 'relazioni', nome: 'Relazioni (stima e tratti)',
    prepara(ctx, mondo, seme) {
      r?.chiudi(); g?.chiudi()
      iscriviRelazioni()
      const valori = chiama<{ valori: Record<string, unknown> }>(ctx, 'motore.regole', { campagna: mondo.campagna, motore: 'relazioni' }).valori
      g = new Giornale(fileDelGiornale(ctx.dati, mondo.campagna))
      r = new Relazioni(g, { regole: () => valori })
      d = dado(figlio(seme, 'paese'))
      persone = mondo.persone.map((p) => p.chiave)
      famigliaDi = new Map()
      for (const p of mondo.persone) (famigliaDi.get(p.famiglia) ?? famigliaDi.set(p.famiglia, []).get(p.famiglia)!).push(p.chiave)
      letti = []; ultimi = []; annullato = null; adesso = 0; campioni = 0; coppia = null; riassunti = 0
      for (const k of Object.keys(gradini)) delete gradini[k]
      // la storia di partenza: famiglie, qualche alleanza, i tratti tirati dal seme di ogni persona
      const nuovi: FattoNuovo[] = []
      for (const membri of famigliaDi.values()) for (let i = 0; i < membri.length; i++) for (let j = i + 1; j < membri.length; j++) nuovi.push(r.fattoLegame(membri[i], membri[j], 'famiglia', 0, 'banco'))
      for (let i = 0; i < Math.round(persone.length / 10); i++) { const a = aCaso(), b = aCaso(); if (a !== b) nuovi.push(r.fattoLegame(a, b, d.scegli(['alleanza', 'lavoro']), 0, 'banco')) }
      const perFamiglia = { carattere: [] as string[], ideale: [] as string[], difetto: [] as string[] }
      for (const t of r.tratti.values()) if (t.id !== 'diffidente') perFamiglia[t.famiglia].push(t.id)
      for (const p of persone) {
        const t = dado(figlio(seme, `tratti/${p}`))
        for (const [fam, quota] of [['carattere', 0.7], ['ideale', 0.7], ['difetto', 0.5]] as const) if (t.numero() < quota) nuovi.push(r.fattoTratto(p, t.scegli(perFamiglia[fam]), 0, { origine: 'banco' }))
      }
      g.scriviTanti(nuovi)
    },
    scatto(_ctx, s) {
      const rr = rel(), gg = g!
      adesso = s.a
      letti = []
      const nuovi: FattoNuovo[] = []
      for (let i = 0; i < Math.max(1, Math.round(persone.length / 20)); i++) {
        const genere = d.scegli(generi, pesi)
        const chi = aCaso()
        let a = aCaso()
        while (a === chi && persone.length > 1) a = aCaso()
        const testimoni = new Set<string>()
        for (let k = d.intero(0, 3); k > 0; k--) testimoni.add(aCaso())
        // spesso c'è un parente della vittima: così i legami lavorano
        const fam = [...famigliaDi.values()].find((m) => m.includes(a))
        if (fam && fam.length > 1 && d.numero() < 0.5) testimoni.add(d.scegli(fam.filter((x) => x !== a)))
        testimoni.delete(chi); testimoni.delete(a)
        nuovi.push({ genere, chi: [chi], a: [a], testimoni: [...testimoni], gravita: rr.generi.get(genere)!.gravita, segreto: SEGRETI.has(genere) && d.numero() < 0.5, quando: s.a, origine: 'banco', da: 'paese', dati: { scatto: s.numero } })
      }
      ultimi = gg.scriviTanti(nuovi)
      // prima l'Annulla di prova, poi le letture: una stima letta conta solo fatti ancora validi
      if (s.numero % 24 === 0) {
        annullato = gg.annulla(ultimi.at(-1)!.codice, 'prova dell\'Annulla')
      }
      // le letture del Tavolo e delle condizioni: la vittima verso chi l'ha fatto, un testimone, una coppia a caso
      const f = ultimi[0]
      leggi(f.a[0], f.chi[0])
      if (f.testimoni[0]) leggi(f.testimoni[0], f.chi[0])
      leggi(aCaso(), aCaso())
      rr.almeno(f.a[0], f.chi[0], 'Cordiale', adesso)
      if (annullato && s.numero % 24 === 0) leggi(annullato.a[0], annullato.chi[0])
      // una volta al giorno: la lettura veloce (solo i fatti della coppia) deve dare la stessa stima del calcolo pieno
      // (il confronto lo fa la sonda, fuori dalla misura)
      coppia = s.numero % 96 === 1 ? [f.a[0], f.chi[0]] : null
      if (s.numero % 96 === 0) { const a = aCaso(), b = aCaso(); if (a !== b) rr.ritocca(a, b, 20, s.a, { veloce: true, motivo: 'scena al tavolo' }) }
      if (s.numero % 96 === 48) rr.chiudiVeloci()
      // una volta al giorno, a metà mattina: i fatti lievi già dimenticati da tutti diventano conti (Nico 17/12)
      if (s.numero % 96 === 40) riassunti += rr.riassumiSbiaditi(adesso)
    },
    sonde: () => [
      { id: 'scala', famiglia: 'confini', controlla: () => {
        for (const { da, verso, s } of letti) {
          if (s.punti < -100 || s.punti > 100) return `${da}→${verso}: ${s.punti} fuori scala`
          if (s.gradino !== gradinoDi(s.punti)) return `${da}→${verso}: ${s.punti} ma gradino ${s.gradino}`
        }
        return null
      } },
      { id: 'somma-dei-motivi', famiglia: 'conservazione', controlla: () => {
        for (const { da, verso, s } of letti) {
          const somma = Math.max(-100, Math.min(100, s.motivi.reduce((x, m) => x + m.punti, 0)))
          if (somma !== s.punti) return `${da}→${verso}: punti ${s.punti}, motivi ${somma}`
        }
        return null
      } },
      { id: 'solo-cio-che-sa', famiglia: 'coerenza', controlla: () => {
        for (const { da, verso, s } of letti) for (const m of s.motivi) {
          if (!m.fatto.startsWith('FT-') || m.genere === 'legame') continue
          if (!g!.conosce(da, m.fatto)) return `${da}→${verso} conta ${m.fatto} (${m.genere}) che non conosce`
        }
        return null
      } },
      { id: 'annulla', famiglia: 'coerenza', controlla: () => {
        if (!annullato) return null
        for (const p of [...annullato.a, ...annullato.testimoni]) {
          if (rel().stimaVerso(p, annullato.chi[0], adesso).motivi.some((m) => m.fatto === annullato!.codice)) return `${annullato.codice} annullato ma conta ancora per ${p}`
        }
        if (rel().trattiDi(annullato.a[0], adesso).some((t) => g!.fatto(t.fatto)?.dati.per === annullato!.codice)) return `${annullato.codice} annullato ma il tratto nato da lui resta`
        return null
      } },
      { id: 'tratti-che-cambiano', famiglia: 'coerenza', controlla: () => {
        for (const f of ultimi) {
          const dg = rel().generi.get(f.genere)?.diventa
          if (!dg || f.segreto || f.annullato || f.codice === annullato?.codice) continue
          for (const p of f.a) if (!rel().trattiDi(p, adesso).some((t) => t.tratto === dg.tratto)) return `${p} ha subito ${f.codice} (${f.genere}) ma non è ${dg.tratto}`
        }
        return null
      } },
      { id: 'veloce-uguale-al-pieno', famiglia: 'coerenza', controlla: () => {
        if (!coppia) return null
        const [da, verso] = coppia
        const pieno = rel().stimeDi(da, adesso)?.get(verso)?.punti ?? 0, veloce = rel().stimaVerso(da, verso, adesso).punti
        return pieno === veloce ? null : `${da}→${verso}: lettura veloce ${veloce}, calcolo pieno ${pieno}`
      } },
      { id: 'ascoltatori', famiglia: 'isolamento', controlla: () => {
        const e = g!.errori()
        return e.length ? `${e.length} errori degli ascoltatori, il primo: ${e[0].chi} su ${e[0].fatto}: ${e[0].errore}` : null
      } },
      { id: 'niente-estremi-in-massa', famiglia: 'derive', controlla: () => {
        if (campioni < 200) return null
        const estremi = Object.entries(gradini).filter(([k]) => ESTREMI.has(k)).reduce((x, [, n]) => x + n, 0)
        return estremi / campioni > 0.5 ? `${Math.round((estremi / campioni) * 100)}% delle stime lette agli estremi` : null
      } },
    ],
    stato() {
      const rr = rel()
      const righe = persone.slice(0, 10).map((p) => {
        const s = rr.stimeDi(p, adesso)
        const t = rr.trattiDi(p, adesso).map((x) => x.tratto).sort().join(',')
        return `${p}[${t}]:${s ? [...s].sort(([a], [b]) => (a < b ? -1 : 1)).map(([v, x]) => `${v}=${x.punti}`).join(',') : 'spento'}`
      })
      return `${g!.conti().fatti}/${impronta(righe.join('|')).toString(16)}`
    },
    distribuzioni() {
      const rr = rel()
      const tutte: Record<string, number> = {}
      let conti = 0
      // un campione fisso di 100 persone: tutte le loro stime (la mappa intera costerebbe troppo a 50.000)
      for (const p of persone.slice(0, 100)) for (const s of rr.stimeDi(p, adesso)?.values() ?? []) { tutte[s.gradino] = (tutte[s.gradino] ?? 0) + 1; conti++ }
      const tratti: Record<string, number> = {}
      for (const p of persone) for (const t of rr.trattiDi(p, adesso)) tratti[t.tratto] = (tratti[t.tratto] ?? 0) + 1
      return { gradini: tutte, letti: { ...gradini }, tratti, stime: { campione: conti, riassunti } }
    },
    fine() { r?.chiudi(); g?.chiudi(); r = null; g = null },
  }
}
