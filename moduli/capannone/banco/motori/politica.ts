// LA POLITICA SUL BANCO (tappa 1: fazioni e membri). Dallo scenario nascono il governo del villaggio, una gilda per
// mestiere, le casate delle famiglie più grandi e una banda segreta, coi ranghi tirati dal seme. A ogni scatto il paese
// scrive fatti del catalogo delle relazioni fra persone (e ogni tanto fra fazioni); il motore legge come farebbero il
// Tavolo e le condizioni dei nodi la stima della fazione della vittima verso chi ha fatto il fatto. Ogni giorno un cambio
// di capo, un'uscita e l'Annulla di un'uscita. Le sonde controllano scala, capo unico, ranghi coerenti, che la fazione
// conti solo ciò che sa e l'Annulla. Usa un giornale suo, finché il giro «tutto insieme» non porta quello condiviso.

import { join } from 'node:path'
import { chiama } from '../../../../server/porta.ts'
import type { Fatto, FattoNuovo, Gravita } from '../../forme/fatti.ts'
import type { Stima } from '../../forme/relazioni.ts'
import { Giornale } from '../../motori/giornale/giornale.ts'
import { Politica, iscriviPolitica } from '../../motori/politica/politica.ts'
import { Governi } from '../../motori/politica/governi.ts'
import { gradinoDi } from '../../motori/relazioni/relazioni.ts'
import CATALOGO from '../../motori/relazioni/catalogo.json' with { type: 'json' }
import type { MotoreBanco } from '../motore.ts'
import { dado, figlio, impronta, type Dado } from '../seme.ts'

/** Quanto spesso succede ogni genere fra persone (solo banco, non è una taratura del gioco). */
const FREQUENZE: Record<string, number> = { cortesia: 30, pagamento: 20, dono: 6, aiuto: 5, insulto: 12, imbroglio: 4, minaccia: 3, rissa: 2, tradimento: 0.5 }
const GRAVITA = new Map(CATALOGO.generi.map((g) => [g.id, g.gravita as Gravita]))

export function motorePolitica(): MotoreBanco {
  let g: Giornale | null = null
  let p: Politica | null = null
  let gv: Governi | null = null
  let ultimaMorte: string | null = null
  let morti = 0, scomparsi = 0, confermate = 0, scartate = 0
  let d: Dado = dado(0)
  let persone: string[] = []
  let adesso = 0
  let letti: { fazione: string; verso: string; s: Stima }[] = []
  let uscita: { fatto: Fatto; persona: string; fazione: string; rango: string } | null = null
  const gradini: Record<string, number> = {}
  const pol = () => { if (!p) throw new Error('Politica non preparata'); return p }
  const generi = Object.keys(FREQUENZE), pesi = generi.map((x) => FREQUENZE[x])
  const aCaso = () => persone[d.intero(0, persone.length - 1)]

  const leggi = (fazione: string, verso: string) => {
    const s = pol().stimaVerso(fazione, verso, adesso)
    letti.push({ fazione, verso, s })
    gradini[s.gradino] = (gradini[s.gradino] ?? 0) + 1
  }

  return {
    id: 'politica', nome: 'Politica e fazioni',
    prepara(ctx, mondo, seme) {
      gv?.chiudi(); p?.chiudi(); g?.chiudi()
      iscriviPolitica()
      const valori = chiama<{ valori: Record<string, unknown> }>(ctx, 'motore.regole', { campagna: mondo.campagna, motore: 'politica' }).valori
      g = new Giornale(join(ctx.dati, 'capannone', `${mondo.campagna}-banco-politica.db`))
      p = new Politica(g, { regole: () => valori })
      // i primi cinque abitanti sono «legati alla storia»; la stima per i voti è un numero fisso dal seme della coppia
      const legati = new Set(mondo.persone.slice(0, 5).map((x) => x.chiave))
      gv = new Governi(p, { legatoAStoria: (x) => legati.has(x), trama: (x) => (legati.has(x) ? [`N-${x}`] : []), stima: (da, verso) => figlio(seme, `${da}>${verso}`) % 101 - 50 })
      morti = 0; scomparsi = 0; confermate = 0; scartate = 0
      d = dado(figlio(seme, 'paese'))
      persone = mondo.persone.map((x) => x.chiave)
      letti = []; uscita = null; adesso = 0
      for (const k of Object.keys(gradini)) delete gradini[k]
      const r = dado(figlio(seme, 'fazioni'))
      const metti = (codice: string, membri: string[], capo: string) => {
        for (const m of membri) pol().entra(m, codice, m === capo ? 'capo' : r.numero() < 0.15 ? 'dignitario' : r.numero() < 0.2 ? 'affiliato' : 'membro', 0, 'banco')
      }
      // il governo del villaggio: un capo e qualche consigliere
      pol().fonda({ codice: 'FZ-GOV', nome: `Consiglio di ${mondo.ricetta.nome}`, tipo: 'governo', sede: mondo.luogo }, 0, 'banco')
      const consiglio = [...new Set(Array.from({ length: Math.min(5, persone.length) }, () => persone[r.intero(0, persone.length - 1)]))]
      for (const [i, m] of consiglio.entries()) pol().entra(m, 'FZ-GOV', i === 0 ? 'capo' : 'dignitario', 0, 'banco')
      // una gilda per mestiere con almeno tre persone
      const perMestiere = new Map<string, string[]>()
      for (const x of mondo.persone) (perMestiere.get(x.mestiere) ?? perMestiere.set(x.mestiere, []).get(x.mestiere)!).push(x.chiave)
      for (const [mestiere, membri] of [...perMestiere].sort(([a], [b]) => (a < b ? -1 : 1))) {
        if (membri.length < 3) continue
        pol().fonda({ codice: `FZ-G-${mestiere}`, nome: `Gilda dei ${mestiere}`, tipo: 'gilda', segretezza: 'discreta' }, 0, 'banco')
        metti(`FZ-G-${mestiere}`, membri, membri[r.intero(0, membri.length - 1)])
      }
      // le casate: le famiglie più grandi, capo il più anziano
      const famiglie = new Map<string, typeof mondo.persone>()
      for (const x of mondo.persone) (famiglie.get(x.famiglia) ?? famiglie.set(x.famiglia, []).get(x.famiglia)!).push(x)
      const grandi = [...famiglie].sort(([a, x], [b, y]) => y.length - x.length || (a < b ? -1 : 1)).slice(0, Math.max(1, Math.ceil(persone.length / 100)))
      for (const [fam, membri] of grandi) {
        pol().fonda({ codice: `FZ-C-${fam}`, nome: `Casata ${fam}`, tipo: 'casata' }, 0, 'banco')
        const capo = [...membri].sort((a, b) => b.eta - a.eta || (a.chiave < b.chiave ? -1 : 1))[0].chiave
        metti(`FZ-C-${fam}`, membri.map((x) => x.chiave), capo)
      }
      // il governo del villaggio: consiglio elettivo; il feudo della casata più grande: signoria ereditaria
      const g1 = gv!
      g1.istituisci({ area: 'A-VILLAGGIO', forma: 'consiglio', origineForma: 'libera', successione: 'elettiva', fazione: 'FZ-GOV',
        cariche: [{ id: 'presidente', nome: 'Presidente', reggente: true }, { id: 'tesoriere', nome: 'Tesoriere', nominataDa: 'presidente' }, { id: 'capitano', nome: 'Capitano della guardia' }] }, 0, 'banco')
      for (const [i, c] of ['presidente', 'tesoriere', 'capitano'].entries()) if (consiglio[i]) g1.nomina('A-VILLAGGIO', c, consiglio[i], 0, 'banco')
      const [famFeudo] = grandi[0]
      g1.istituisci({ area: `feudo-${famFeudo}`, forma: 'signoria', origineForma: 'libera', successione: 'ereditaria', fazione: `FZ-C-${famFeudo}`,
        cariche: [{ id: 'signore', nome: 'Signore', reggente: true }, { id: 'castellano', nome: 'Castellano', nominataDa: 'signore' }] }, 0, 'banco')
      const casa = pol().membri(`FZ-C-${famFeudo}`)
      g1.nomina(`feudo-${famFeudo}`, 'signore', casa[0].persona, 0, 'banco')
      if (casa[1]) g1.nomina(`feudo-${famFeudo}`, 'castellano', casa[1].persona, 0, 'banco')
      // una banda segreta
      pol().fonda({ codice: 'FZ-BANDA', nome: 'La Mano', tipo: 'banda', segretezza: 'segreta' }, 0, 'banco')
      const banda = [...new Set(Array.from({ length: Math.max(2, Math.round(persone.length * 0.03)) }, () => persone[r.intero(0, persone.length - 1)]))]
      metti('FZ-BANDA', banda, banda[0])
    },
    scatto(_ctx, s) {
      const pp = pol(), gg = g!
      adesso = s.a
      letti = []
      const nuovi: FattoNuovo[] = []
      for (let i = 0; i < Math.max(1, Math.round(persone.length / 20)); i++) {
        const genere = d.scegli(generi, pesi)
        const chi = aCaso()
        let a = aCaso()
        while (a === chi && persone.length > 1) a = aCaso()
        const t = aCaso()
        nuovi.push({ genere, chi: [chi], a: [a], testimoni: t === chi || t === a ? [] : [t], gravita: GRAVITA.get(genere), segreto: genere === 'imbroglio' && d.numero() < 0.5, quando: s.a, origine: 'banco', da: 'paese' })
      }
      // ogni 8 ore un fatto fra due fazioni
      const fazioni = pp.fazioni().map((f) => f.codice)
      if (s.numero % 32 === 0 && fazioni.length > 1) {
        const x = d.scegli(fazioni), y = d.scegli(fazioni.filter((f) => f !== x))
        nuovi.push({ genere: d.scegli(['aiuto', 'insulto', 'imbroglio', 'dono']), chi: [x], a: [y], quando: s.a, origine: 'banco', da: 'paese' })
      }
      const scritti = gg.scriviTanti(nuovi)
      // una volta al giorno: un cambio di capo in una fazione a caso, un'uscita, e l'Annulla dell'uscita del giorno prima
      if (s.numero % 96 === 10) {
        const fz = d.scegli(fazioni), membri = pp.membri(fz)
        if (membri.length > 1) pp.entra(d.scegli(membri.filter((m) => m.rango !== 'capo')).persona, fz, 'capo', s.a, 'banco')
      }
      // le morti: una al giorno, spesso fra chi ha una carica (per provare le successioni); i legati alla storia scompaiono
      if (s.numero % 96 === 60) {
        const gg2 = gv!
        const titolari = gg2.aree().flatMap((a) => gg2.cariche(a)).map((t) => t.persona).filter((x): x is string => !!x && gg2.vivo(x))
        const chi = titolari.length && d.numero() < 0.5 ? d.scegli(titolari) : d.numero() < 0.2 ? persone[d.intero(0, 4)] : aCaso()
        if (gg2.vivo(chi)) {
          const m = gg.scrivi({ genere: 'morte', chi: [chi], quando: s.a, origine: 'banco', da: 'paese', dati: d.numero() < 0.3 ? { storia: true } : {} })
          if (gg.fatto(m.codice)?.annullato) scomparsi++; else morti++
          ultimaMorte = m.codice
        }
      }
      // il master: ogni due giorni decide la proposta più vecchia (una su tre la scarta); ogni cinque annulla una morte
      if (s.numero % 192 === 80) {
        const pr = gv!.proposte()[0]
        if (pr) { if (d.numero() < 0.33) { gv!.scarta(pr.codice, s.a); scartate++ } else { gv!.conferma(pr.codice, s.a); confermate++ } }
      }
      if (s.numero % 480 === 70 && ultimaMorte && !gg.fatto(ultimaMorte)?.annullato) { gg.annulla(ultimaMorte, 'prova dell\'Annulla della morte'); ultimaMorte = null }
      if (s.numero % 96 === 20) {
        if (uscita && !gg.fatto(uscita.fatto.codice)?.annullato) gg.annulla(uscita.fatto.codice, 'prova dell\'Annulla')
        uscita = null
        const fz = d.scegli(fazioni), m = pp.membri(fz).filter((x) => x.rango !== 'capo')
        if (m.length) { const x = d.scegli(m); uscita = { fatto: pp.esce(x.persona, fz, s.a, { cacciato: d.numero() < 0.3, origine: 'banco' }), persona: x.persona, fazione: fz, rango: x.rango } }
      }
      // le letture come al tavolo, a fine scatto (dopo i cambi di membri): una fazione verso uno dei quattro «PG» del
      // paese (P-00006…P-00009, letti di continuo), una fazione verso un'altra (le mosse), e una lettura a freddo: la
      // fazione della vittima verso chi ha fatto il primo fatto dello scatto
      const fa = fazioni[s.numero % fazioni.length]
      leggi(fa, persone[5 + (s.numero % 4)] ?? aCaso())
      let fb = fazioni[(s.numero * 7 + 1) % fazioni.length]
      if (fb === fa) fb = fazioni[(s.numero + 1) % fazioni.length]
      if (fb !== fa) leggi(fa, fb)
      const f0 = scritti[0], fz0 = pp.fazioniDi(f0.a[0])[0]
      if (fz0) leggi(fz0.fazione, f0.chi[0])
    },
    sonde: () => [
      { id: 'scala', famiglia: 'confini', controlla: () => {
        for (const { fazione, verso, s } of letti) {
          if (s.punti < -100 || s.punti > 100) return `${fazione}→${verso}: ${s.punti} fuori scala`
          if (!s.spento && s.gradino !== gradinoDi(s.punti)) return `${fazione}→${verso}: ${s.punti} ma gradino ${s.gradino}`
        }
        return null
      } },
      { id: 'capo-unico', famiglia: 'coerenza', controlla: () => {
        for (const f of pol().fazioni()) { const n = pol().membri(f.codice).filter((m) => m.rango === 'capo').length; if (n > 1) return `${f.codice} ha ${n} capi` }
        return null
      } },
      { id: 'ranghi-coerenti', famiglia: 'conservazione', controlla: () => {
        for (const x of persone.slice(0, 50)) for (const m of pol().fazioniDi(x)) {
          if (pol().rango(x, m.fazione) !== m.rango) return `${x} in ${m.fazione}: ${m.rango} da una parte, ${pol().rango(x, m.fazione)} dall'altra`
          if (g!.fatto(m.fatto)?.annullato) return `${x} in ${m.fazione} tenuto da un legame annullato (${m.fatto})`
        }
        return null
      } },
      { id: 'solo-cio-che-sa', famiglia: 'coerenza', controlla: () => {
        for (const { fazione, verso, s } of letti) for (const m of s.motivi) {
          if (!m.fatto.startsWith('FT-') || m.genere === 'legame') continue
          const f = g!.fatto(m.fatto)
          if (!f || !pol().sa(fazione, f)) return `${fazione}→${verso} conta ${m.fatto} (${m.genere}) che non conosce`
        }
        return null
      } },
      { id: 'uscita-annullata', famiglia: 'coerenza', controlla: () => {
        if (!uscita || !g!.fatto(uscita.fatto.codice)?.annullato) return null
        const r = pol().rango(uscita.persona, uscita.fazione)
        return r ? null : `uscita ${uscita.fatto.codice} annullata ma ${uscita.persona} non è tornato in ${uscita.fazione}`
      } },
      { id: 'titolari-vivi', famiglia: 'coerenza', controlla: () => {
        const aperte = new Set(gv!.proposte().map((x) => `${x.area}|${x.carica}`))
        for (const a of gv!.aree()) for (const t of gv!.cariche(a)) if (t.persona && !gv!.vivo(t.persona) && !aperte.has(`${a}|${t.carica}`)) return `${a}/${t.carica} tenuta da ${t.persona}, morto, senza proposta aperta`
        return null
      } },
      { id: 'proposte-solo-reggente', famiglia: 'confini', controlla: () => {
        for (const x of gv!.proposte()) if (!gv!.governo(x.area)?.cariche.find((c) => c.id === x.carica)?.reggente) return `proposta ${x.codice} per ${x.carica}, che non è il reggente`
        return null
      } },
      { id: 'immortali', famiglia: 'coerenza', controlla: () => {
        for (const x of persone.slice(0, 5)) if (!gv!.vivo(x) && !g!.leggi({ persona: x, generi: ['morte'], limite: 5 }).some((f) => f.dati.storia === true)) return `${x} è legato alla storia ma è morto fuori dalla storia`
        return null
      } },
      { id: 'ascoltatori', famiglia: 'isolamento', controlla: () => {
        const e = g!.errori()
        return e.length ? `${e.length} errori degli ascoltatori, il primo: ${e[0].chi} su ${e[0].fatto}: ${e[0].errore}` : null
      } },
    ],
    stato() {
      const pp = pol()
      const righe = pp.fazioni().map((f) => `${f.codice}:${pp.membri(f.codice).map((m) => `${m.persona}=${m.rango}`).join(',')}:${persone.slice(0, 5).map((x) => pp.stimaVerso(f.codice, x, adesso).punti).join(',')}`)
      for (const a of gv!.aree()) righe.push(`${a}:${gv!.governo(a)!.fazione}:${gv!.cariche(a).map((t) => `${t.carica}=${t.persona}`).join(',')}`)
      return `${g!.conti().fatti}/${impronta(righe.join('|')).toString(16)}`
    },
    distribuzioni() {
      const ranghi: Record<string, number> = {}
      for (const f of pol().fazioni()) for (const m of pol().membri(f.codice)) ranghi[m.rango] = (ranghi[m.rango] ?? 0) + 1
      return { gradini: { ...gradini }, ranghi, fazioni: { quante: pol().fazioni().length }, governi: { morti, scomparsi, confermate, scartate, aperte: gv!.proposte().length, segnalati: gv!.segnalazioni(adesso).length } }
    },
    fine() { gv?.chiudi(); p?.chiudi(); g?.chiudi(); gv = null; p = null; g = null },
  }
}
