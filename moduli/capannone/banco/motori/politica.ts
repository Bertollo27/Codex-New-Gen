// LA POLITICA SUL BANCO (tappe 1-6, con l'influenza sulle aree, le mosse e il bilancio di beni ed eserciti a settimana: fazioni, membri, governi e successioni, casate). Dallo scenario nascono il governo
// del villaggio, una gilda per mestiere, le casate (generate dal motore con le famiglie più grandi, avi compresi) e una
// banda segreta, coi ranghi tirati dal seme. Ogni settimana un matrimonio fra due casate, ogni giorno un avo aperto.
// I fatti fra persone li scrive il paese di prova (banco/motori/paese.ts, il carico comune) sul giornale condiviso del
// giro: giro «paese + politica». Il motore aggiunge solo il suo: ogni 8 ore un fatto fra due fazioni, ogni giorno un
// cambio di capo, un'uscita, l'Annulla dell'uscita del giorno prima e una morte; il master decide le proposte e ogni tanto
// annulla una morte. Poi legge come farebbero il Tavolo e le condizioni dei nodi: una fazione verso un «PG», una fazione
// verso un'altra, e a freddo la fazione della vittima verso chi ha fatto il primo fatto del paese nello scatto (senza il
// paese, una coppia a caso). Le sonde controllano scala, capo unico, ranghi coerenti, che la fazione conti solo ciò che
// sa, l'Annulla, titolari vivi, proposte e immortali.

import { chiama } from '../../../../server/porta.ts'
import type { Fatto, FattoNuovo } from '../../forme/fatti.ts'
import type { Stima } from '../../forme/relazioni.ts'
import type { Giornale } from '../../motori/giornale/giornale.ts'
import { Politica, iscriviPolitica } from '../../motori/politica/politica.ts'
import { Governi } from '../../motori/politica/governi.ts'
import { Casate } from '../../motori/politica/casate.ts'
import { Influenza } from '../../motori/politica/influenza.ts'
import { Mosse } from '../../motori/politica/mosse.ts'
import { Patrimoni } from '../../motori/politica/patrimoni.ts'
import { gradinoDi } from '../../motori/relazioni/relazioni.ts'
import type { MotoreBanco } from '../motore.ts'
import { FIRMA_PAESE } from './paese.ts'
import { dado, figlio, impronta, type Dado } from '../seme.ts'

/** La firma dei fatti che scrive il banco della politica (il suo carico, contato a parte da quello del paese). */
const FIRMA = 'banco-politica'
/** Le firme del motore politico e del suo banco: il suo lavoro, senza il paese né gli altri motori del giro. */
const FIRME = [FIRMA, 'politica', 'politica-governi', 'politica-casate', 'politica-stime', 'politica-influenza', 'politica-mosse', 'politica-patrimoni']

/** Le parole di un pacchetto di prova (solo banco): titoli dal più alto, nomi. */
const PAROLE = {
  titoli: ['duca', 'conte', 'barone', 'cavaliere'],
  nomiCasata: ['Alberi', 'Corvi', 'Fonti', 'Lame', 'Torri', 'Ponti', 'Querce', 'Venti', 'Rocche', 'Spighe'],
  nomi: { m: ['Aldo', 'Bruno', 'Carlo', 'Dario', 'Enzo', 'Furio'], f: ['Anna', 'Bice', 'Clara', 'Dora', 'Elsa', 'Flora'] },
}

export function motorePolitica(): MotoreBanco {
  let g: Giornale | null = null
  let p: Politica | null = null
  let gv: Governi | null = null
  let cs: Casate | null = null
  let inf: Influenza | null = null
  let mo: Mosse | null = null
  let pa: Patrimoni | null = null
  const conti = { arruolati: 0, disertori: 0, comprati: 0, venduti: 0 }
  const esiti: Record<string, number> = {}
  let ultimoSpostamento: string | null = null
  const AREE = ['A-VILLAGGIO', 'A-Q1', 'A-Q2', 'A-Q3', 'A-Q4']
  const MADRE: Record<string, string> = { 'A-Q1': 'A-VILLAGGIO', 'A-Q2': 'A-VILLAGGIO', 'A-Q3': 'A-VILLAGGIO', 'A-Q4': 'A-Q3' }
  const stati: Record<string, number> = {}
  let matrimoni = 0, aperti = 0, nati = 0, vecchi = 0, decise = 0
  let ultimaMorte: string | null = null
  let morti = 0, scomparsi = 0, confermate = 0, scartate = 0
  let d: Dado = dado(0)
  let persone: string[] = []
  let adesso = 0
  let letti: { fazione: string; verso: string; s: Stima }[] = []
  let uscita: { fatto: Fatto; persona: string; fazione: string; rango: string } | null = null
  const gradini: Record<string, number> = {}
  const miei = () => FIRME.reduce((n, f) => n + g!.conti(f).fatti, 0)
  const pol = () => { if (!p) throw new Error('Politica non preparata'); return p }
  let smetti: (() => void) | null = null
  let dalPaese: Fatto[] = []
  const aCaso = () => persone[d.intero(0, persone.length - 1)]

  const leggi = (fazione: string, verso: string) => {
    const s = pol().stimaVerso(fazione, verso, adesso)
    letti.push({ fazione, verso, s })
    gradini[s.gradino] = (gradini[s.gradino] ?? 0) + 1
  }

  return {
    id: 'politica', nome: 'Politica e fazioni',
    prepara(ctx, mondo, seme) {
      mo?.chiudi(); inf?.chiudi(); cs?.chiudi(); gv?.chiudi(); p?.chiudi(); smetti?.()
      if (!mondo.giornale) throw new Error('La politica legge il giornale condiviso del giro (mondo.giornale)')
      iscriviPolitica()
      const valori = chiama<{ valori: Record<string, unknown> }>(ctx, 'motore.regole', { campagna: mondo.campagna, motore: 'politica' }).valori
      g = mondo.giornale
      // solo banco: una stagione a settimana, così in un mese di giro le casate vive lavorano quattro volte
      const regole = { ...valori, 'casate.vive.stagione': 7 }
      p = new Politica(g, { regole: () => regole })
      dalPaese = []
      smetti = g.ascolta('banco-politica', '*', (f, cosa) => { if (cosa === 'scritto' && f.da === FIRMA_PAESE) dalPaese.push(f) })
      // i primi cinque abitanti sono «legati alla storia»; la stima per i voti è un numero fisso dal seme della coppia
      const legati = new Set(mondo.persone.slice(0, 5).map((x) => x.chiave))
      gv = new Governi(p, {
        legatoAStoria: (x) => legati.has(x), trama: (x) => (legati.has(x) ? [`N-${x}`] : []), stima: (da, verso) => figlio(seme, `${da}>${verso}`) % 101 - 50,
        linea: (x) => cs!.linea(x), erede: (fz, morto, vivo) => cs!.erede(fz, morto, vivo),
      })
      inf = new Influenza(p, { padre: (a) => MADRE[a] ?? null })
      ultimoSpostamento = null
      for (const k of Object.keys(stati)) delete stati[k]
      cs = new Casate(p, { seme, parole: PAROLE, rangoCariche: (x) => (gv!.caricheDi(x).length ? 8 : 0) })
      matrimoni = 0; aperti = 0; nati = 0; vecchi = 0; decise = 0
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
      // le casate: le genera il motore (tappa 3) offrendogli le famiglie più grandi; niente storia né lore sul banco
      const famiglie = new Map<string, typeof mondo.persone>()
      for (const x of mondo.persone) (famiglie.get(x.famiglia) ?? famiglie.set(x.famiglia, []).get(x.famiglia)!).push(x)
      const grandi = [...famiglie].sort(([a, x], [b, y]) => y.length - x.length || (a < b ? -1 : 1))
        .map(([, membri]) => membri.map((x) => ({ codice: x.chiave, anno: -x.eta, sesso: (figlio(seme, `sesso/${x.chiave}`) % 2 ? 'm' : 'f') as 'm' | 'f' })))
      const casate = cs.genera('A-VILLAGGIO', { abitanti: persone.length, famiglie: grandi, fattore: 2.5, sede: mondo.luogo, origine: 'banco' })
      // il governo del villaggio: consiglio elettivo; il feudo della casata più grande: signoria ereditaria
      const g1 = gv!
      g1.istituisci({ area: 'A-VILLAGGIO', forma: 'consiglio', origineForma: 'libera', successione: 'elettiva', fazione: 'FZ-GOV',
        cariche: [{ id: 'presidente', nome: 'Presidente', reggente: true }, { id: 'tesoriere', nome: 'Tesoriere', nominataDa: 'presidente' }, { id: 'capitano', nome: 'Capitano della guardia' }] }, 0, 'banco')
      for (const [i, c] of ['presidente', 'tesoriere', 'capitano'].entries()) if (consiglio[i]) g1.nomina('A-VILLAGGIO', c, consiglio[i], 0, 'banco')
      const feudo = casate[0].codice
      g1.istituisci({ area: `feudo-${feudo}`, forma: 'signoria', origineForma: 'libera', successione: 'ereditaria', fazione: feudo,
        cariche: [{ id: 'signore', nome: 'Signore', reggente: true, rango: 9 }, { id: 'castellano', nome: 'Castellano', nominataDa: 'signore', rango: 7 }] }, 0, 'banco')
      const casa = pol().membri(feudo)
      g1.nomina(`feudo-${feudo}`, 'signore', casa[0].persona, 0, 'banco')
      if (casa[1]) g1.nomina(`feudo-${feudo}`, 'castellano', casa[1].persona, 0, 'banco')
      // una banda segreta
      pol().fonda({ codice: 'FZ-BANDA', nome: 'La Mano', tipo: 'banda', segretezza: 'segreta' }, 0, 'banco')
      const banda = [...new Set(Array.from({ length: Math.max(2, Math.round(persone.length * 0.03)) }, () => persone[r.intero(0, persone.length - 1)]))]
      metti('FZ-BANDA', banda, banda[0])
      // l'influenza di partenza: il consiglio governa il villaggio (quartieri ereditati), la casata del feudo il feudo
      inf.semina('A-VILLAGGIO', pol().fazioni().filter((f) => f.codice !== 'FZ-GOV').map((f) => ({ fazione: f.codice })).concat([{ fazione: 'FZ-GOV', governa: true } as { fazione: string; governa?: boolean }]), 0, seme, 'banco')
      inf.semina(`feudo-${feudo}`, [{ fazione: feudo, governa: true }, { fazione: 'FZ-BANDA' }], 0, seme, 'banco')
      // beni ed eserciti (tappa 6): gli abitanti stanno nel villaggio (i quartieri ereditano l'influenza, non si contano
      // due volte) e nel feudo; le mosse leggono ricchezza e forza da oro e soldati
      const aree = () => [...AREE, `feudo-${feudo}`]
      const abitanti = (a: string) => (a === 'A-VILLAGGIO' ? persone.length : a.startsWith('feudo-') ? 100 : 0)
      pa = new Patrimoni(p, { influenza: inf, governi: gv!, seme, aree, abitanti, attitudini: (f) => mo!.attitudini(f) })
      mo = new Mosse(p, { influenza: inf, governi: gv!, seme, aree, risorse: (f, r) => pa!.valore(f, r) })
      pa.semina(0, 'banco')
      for (const k of Object.keys(conti) as (keyof typeof conti)[]) conti[k] = 0
      for (const k of Object.keys(esiti)) delete esiti[k]
    },
    scatto(_ctx, s) {
      const pp = pol(), gg = g!
      adesso = s.a
      letti = []
      // i fatti fra persone di questo scatto li ha scritti il paese (se c'è)
      const delPaese = dalPaese
      dalPaese = []
      const nuovi: FattoNuovo[] = []
      // ogni 8 ore un fatto fra due fazioni
      const fazioni = pp.fazioni().map((f) => f.codice)
      if (s.numero % 32 === 0 && fazioni.length > 1) {
        const x = d.scegli(fazioni), y = d.scegli(fazioni.filter((f) => f !== x))
        nuovi.push({ genere: d.scegli(['aiuto', 'insulto', 'imbroglio', 'dono']), chi: [x], a: [y], quando: s.a, origine: 'banco', da: FIRMA })
      }
      if (nuovi.length) gg.scriviTanti(nuovi)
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
          const m = gg.scrivi({ genere: 'morte', chi: [chi], quando: s.a, origine: 'banco', da: FIRMA, dati: d.numero() < 0.3 ? { storia: true } : {} })
          if (gg.fatto(m.codice)?.annullato) scomparsi++; else morti++
          ultimaMorte = m.codice
        }
      }
      // le casate: ogni settimana un matrimonio fra due casate (due vivi senza coniuge), ogni giorno il master apre un avo
      const cc = cs!
      if (s.numero % 672 === 300) {
        const tutte = cc.casate()
        const liberi = (c: string) => cc.albero(c).filter((r) => !r.storico && !r.coniugi.length && gv!.vivo(r.persona) && r.casata === c && r.nato <= -18).map((r) => r.persona)
        if (tutte.length > 1) {
          const a = d.scegli(tutte).codice, b = d.scegli(tutte.filter((c) => c.codice !== a)).codice
          const la = liberi(a), lb = liberi(b)
          if (la.length && lb.length) { cc.sposa(d.scegli(la), d.scegli(lb), s.a, 'banco'); matrimoni++ }
        }
      }
      // le mosse della settimana (il motore controlla da sé se la settimana è cambiata)
      const sett = mo!.settimana(s.a)
      const bil = pa!.settimana(s.a)
      if (bil) { conti.arruolati += bil.arruolati; conti.disertori += bil.disertori; conti.comprati += bil.comprati; conti.venduti += bil.venduti }
      if (sett) for (const m of mo!.fatte(s.a)) esiti[m.esito] = (esiti[m.esito] ?? 0) + 1
      // la stagione delle casate vive (il motore controlla da sé se è cambiata); i neonati hanno una chiave fissa
      const st = cc.stagione(s.a, { vivo: (x) => gv!.vivo(x), nuovaPersona: (chiave) => `N-${impronta(chiave).toString(36)}` })
      if (st) { nati += st.nati; vecchi += st.morti }
      if (s.numero % 96 === 40) {
        const cima = cc.casate().flatMap((c) => cc.albero(c.codice)).filter((r) => r.storico && !r.genitori.length)
        if (cima.length) { cc.apriAvo(d.scegli(cima).persona, s.a); aperti++ }
      }
      // il master: ogni due giorni decide la proposta più vecchia (una su tre la scarta); ogni cinque annulla una morte
      if (s.numero % 192 === 80) {
        const pr = gv!.proposte()[0]
        if (pr) { if (d.numero() < 0.33) { gv!.scarta(pr.codice, s.a); scartate++ } else { gv!.conferma(pr.codice, s.a); confermate++ } }
        const pm = mo!.proposte()[0]
        if (pm) { if (d.numero() < 0.33) mo!.scarta(pm.codice, s.a); else { const x = mo!.conferma(pm.codice, s.a); esiti[String(x.dati.esito)] = (esiti[String(x.dati.esito)] ?? 0) + 1 } }
        const pc = cc.proposte()[0]
        if (pc) { if (d.numero() < 0.33) cc.scarta(pc.codice, s.a); else cc.conferma(pc.codice, s.a); decise++ }
      }
      // l'influenza: ogni giorno l'esito di una «quest» sposta una fazione in un'area, ogni tre giorni se ne annulla uno,
      // ogni settimana il master fissa a mano un quartiere (lo stacca); poi si legge chi controlla ogni area, come al tavolo
      const ii = inf!
      if (s.numero % 96 === 50) {
        const fz = d.scegli(fazioni), area = d.scegli(AREE)
        ultimoSpostamento = ii.sposta(fz, area, d.intero(-8, 8) || 1, s.a, { origine: 'banco', motivo: 'esito di prova' }).codice
      }
      if (s.numero % 288 === 60 && ultimoSpostamento && !gg.fatto(ultimoSpostamento)?.annullato) { gg.annulla(ultimoSpostamento, 'prova dell\'Annulla'); ultimoSpostamento = null }
      if (s.numero % 672 === 500) ii.imposta(d.scegli(fazioni), d.scegli(AREE.slice(1)), d.intero(20, 90), s.a, { origine: 'master', motivo: 'mano del master' })
      for (const a of [...AREE, ...gv!.aree().filter((x) => x.startsWith('feudo-'))]) { const c = ii.controllo(a); stati[c.stato] = (stati[c.stato] ?? 0) + 1 }
      if (s.numero % 480 === 70 && ultimaMorte && !gg.fatto(ultimaMorte)?.annullato) { gg.annulla(ultimaMorte, 'prova dell\'Annulla della morte'); ultimaMorte = null }
      if (s.numero % 96 === 20) {
        if (uscita && !gg.fatto(uscita.fatto.codice)?.annullato) gg.annulla(uscita.fatto.codice, 'prova dell\'Annulla')
        uscita = null
        const fz = d.scegli(fazioni), m = pp.membri(fz).filter((x) => x.rango !== 'capo')
        if (m.length) { const x = d.scegli(m); uscita = { fatto: pp.esce(x.persona, fz, s.a, { cacciato: d.numero() < 0.3, origine: 'banco' }), persona: x.persona, fazione: fz, rango: x.rango } }
      }
      // le letture come al tavolo, a fine scatto (dopo i cambi di membri): una fazione verso uno dei quattro «PG» del
      // paese (P-00006…P-00009, letti di continuo), una fazione verso un'altra (le mosse), e una volta all'ora una lettura a
      // freddo: la fazione della vittima verso chi ha fatto il primo fatto dello scatto. Carico cambiato dalla PR della
      // lettura leggera (accordo col dirigente, 17/12): prima la lettura a freddo era a ogni scatto; al tavolo quasi tutte
      // le letture passano dalla memoria delle coppie
      const fa = fazioni[s.numero % fazioni.length]
      leggi(fa, persone[5 + (s.numero % 4)] ?? aCaso())
      let fb = fazioni[(s.numero * 7 + 1) % fazioni.length]
      if (fb === fa) fb = fazioni[(s.numero + 1) % fazioni.length]
      if (fb !== fa) leggi(fa, fb)
      if (s.numero % 4 === 0) {
        const f0 = delPaese.find((f) => f.a.length) ?? { a: [aCaso()], chi: [aCaso()] }
        const fz0 = pp.fazioniDi(f0.a[0])[0]
        if (fz0 && fz0.fazione !== f0.chi[0]) leggi(fz0.fazione, f0.chi[0])
      }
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
      { id: 'titolo-al-capo', famiglia: 'coerenza', controlla: () => {
        for (const c of cs!.casate()) {
          const capo = pol().capo(c.codice)
          if (capo && !cs!.titoliDi(capo.persona).includes(c.titolo)) return `${c.codice}: il capo ${capo.persona} non ha il titolo ${c.titolo}`
          if (capo && cs!.rangoSociale(capo.persona).rango <= 6) return `${c.codice}: il capo ${capo.persona} ha rango ${cs!.rangoSociale(capo.persona).rango}, non sopra i mestieri`
        }
        return null
      } },
      { id: 'albero-in-ordine', famiglia: 'coerenza', controlla: () => {
        for (const c of cs!.casate()) for (const r of cs!.albero(c.codice)) {
          if (r.storico && (r.morto === null || r.morto < r.nato)) return `${r.persona}: avo morto ${r.morto} prima di nascere (${r.nato})`
          for (const f of r.figli) { const fr = cs!.ramo(f)!; if (fr.nato - r.nato < 14) return `${r.persona} (${r.nato}) genitore di ${f} (${fr.nato})` }
        }
        return null
      } },
      { id: 'linea-di-vivi', famiglia: 'confini', controlla: () => {
        for (const c of cs!.casate()) { const capo = pol().capo(c.codice); if (!capo) continue; const l = cs!.linea(capo.persona); const s = l.find((x) => cs!.ramo(x)?.storico); if (s) return `${c.codice}: l'avo ${s} è nella linea di successione` }
        return null
      } },
      { id: 'influenza-in-scala', famiglia: 'confini', controlla: () => {
        for (const a of AREE) for (const x of inf!.influenze(a)) if (x.valore < 0 || x.valore > 100) return `${x.fazione} in ${a}: influenza ${x.valore}`
        return null
      } },
      { id: 'controllo-coerente', famiglia: 'coerenza', controlla: () => {
        const v = pol().regoleDi('')
        for (const a of AREE) {
          const c = inf!.controllo(a), [x, y] = inf!.influenze(a)
          if (c.stato === 'controllata' && (c.fazione !== x.fazione || x.valore <= Number(v['influenza.soglia'] ?? 50) || x.valore - (y?.valore ?? 0) < Number(v['influenza.margine'] ?? 15))) return `${a} controllata da ${c.fazione} senza soglia o margine`
        }
        return null
      } },
      { id: 'quartieri-ereditano', famiglia: 'coerenza', controlla: () => {
        for (const [a, madre] of Object.entries(MADRE)) for (const x of inf!.influenze(a)) if (!x.propria && x.valore !== inf!.valore(x.fazione, madre)) return `${x.fazione} in ${a}: ${x.valore}, ma in ${madre} ${inf!.valore(x.fazione, madre)}`
        return null
      } },
      { id: 'mosse-coerenti', famiglia: 'confini', controlla: () => {
        for (const x of mo!.proposte()) if (!mo!.catalogo.mosse.find((m) => m.id === x.mossa)?.grossa) return `proposta ${x.codice} per la mossa ${x.mossa}, che non è grossa`
        for (const f of pol().fazioni()) for (const r of ['ricchezza', 'forza'] as const) { const v = mo!.risorsa(f.codice, r); if (v < 0 || v > 100) return `${f.codice}: ${r} ${v}` }
        return null
      } },
      { id: 'patrimoni-coerenti', famiglia: 'confini', controlla: () => {
        for (const f of pol().fazioni()) {
          const s = pa!.soldati(f.codice), ab = pa!.abitantiDi(f.codice)
          if (s < 0 || !Number.isFinite(pa!.oro(f.codice))) return `${f.codice}: ${s} soldati, ${pa!.oro(f.codice)} oro`
          // il tetto naturale: il mantenimento esponenziale non lascia superare un quinto degli abitanti tenuti
          if (s > ab * 0.2) return `${f.codice}: ${s} soldati su ${ab} abitanti`
          const b = pa!.bilancio(f.codice)
          if (b && b.netto !== b.entrate - b.spese - b.mantenimento) return `${f.codice}: bilancio che non torna`
        }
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
      for (const c of cs!.casate()) righe.push(`${c.codice}:${c.nome}:${c.titolo}:${cs!.albero(c.codice).map((r) => `${r.persona}@${r.nato}`).join(',')}`)
      for (const a of AREE) righe.push(`${a}:${inf!.influenze(a).map((x) => `${x.fazione}=${x.valore}`).join(',')}`)
      for (const f of pp.fazioni()) righe.push(`${f.codice}:${pa!.oro(f.codice)}:${pa!.soldati(f.codice)}:${pa!.beni(f.codice).map((b) => b.tipo).join(',')}`)
      for (const a of gv!.aree()) righe.push(`${a}:${gv!.governo(a)!.fazione}:${gv!.cariche(a).map((t) => `${t.carica}=${t.persona}`).join(',')}`)
      return `${miei()}/${impronta(righe.join('|')).toString(16)}`
    },
    distribuzioni() {
      const ranghi: Record<string, number> = {}
      for (const f of pol().fazioni()) for (const m of pol().membri(f.codice)) ranghi[m.rango] = (ranghi[m.rango] ?? 0) + 1
      return { gradini: { ...gradini }, ranghi, fazioni: { quante: pol().fazioni().length, fatti: miei() }, governi: { morti, scomparsi, confermate, scartate, aperte: gv!.proposte().length, segnalati: gv!.segnalazioni(adesso).length },
        casate: { quante: cs!.casate().length, maggiori: cs!.casate().filter((c) => c.rilievo === 'maggiore').length, persone: cs!.casate().reduce((n, c) => n + cs!.albero(c.codice).length, 0), matrimoni, aperti, nati, vecchi, decise, aperte: cs!.proposte().length },
        controllo: { ...stati },
        mosse: { ...esiti, fatte: mo!.fatte().length, aperte: mo!.proposte().length },
        patrimoni: { ...conti, beni: pol().fazioni().reduce((n, f) => n + pa!.beni(f.codice).length, 0), soldati: pol().fazioni().reduce((n, f) => n + pa!.soldati(f.codice), 0),
          oro: pol().fazioni().reduce((n, f) => n + pa!.oro(f.codice), 0) } }
    },
    fine() { pa?.chiudi(); pa = null; mo?.chiudi(); mo = null; inf?.chiudi(); inf = null; cs?.chiudi(); cs = null; gv?.chiudi(); p?.chiudi(); smetti?.(); smetti = null; gv = null; p = null; g = null },
  }
}
