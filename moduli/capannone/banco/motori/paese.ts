// IL PAESE DI PROVA (attrezzo comune del banco, dirigente 17/12/2026). Non è un motore: è il carico. A ogni scatto
// scrive sul giornale condiviso del giro i fatti sociali di un villaggio che vive (cortesie, pagamenti, insulti, aiuti,
// tradimenti…), uno ogni 20 abitanti, con 0-3 testimoni a caso e spesso un parente della vittima. Firma «paese».
// Così ogni motore, nel giro «paese + motore», misura solo il proprio lavoro, e nel giro «tutto insieme» il carico c'è
// una volta sola. Regola: il carico non si alleggerisce per far passare un motore; se cambia, si scrive nel LEGGIMI del
// capannone (sezione del banco) con la PR.

import type { Fatto, FattoNuovo, Gravita } from '../../forme/fatti.ts'
import type { Catalogo } from '../../forme/relazioni.ts'
import type { Giornale } from '../../motori/giornale/giornale.ts'
import CATALOGO from '../../motori/relazioni/catalogo.json' with { type: 'json' }
import type { MotoreBanco } from '../motore.ts'
import { dado, impronta, type Dado } from '../seme.ts'

/** Quanto spesso succede ogni genere nel paese (solo banco, non è una taratura del gioco). */
export const FREQUENZE: Record<string, number> = {
  cortesia: 30, pagamento: 20, dono: 6, 'lavoro-commissione': 10, aiuto: 5, difesa: 2, salvataggio: 1,
  insulto: 12, 'promessa-mancata': 5, imbroglio: 4, minaccia: 3, rissa: 2, tradimento: 0.5, rapina: 0.5,
  'ferimento-grave': 0.3, uccisione: 0.1, 'sconfitto-vivo': 0.3, 'costretto-fuga': 0.3,
}
/** Generi che metà delle volte succedono di nascosto. */
const SEGRETI = new Set(['imbroglio', 'tradimento', 'rapina'])
/** Fatti ogni scatto: uno ogni tanti abitanti. */
export const ABITANTI_PER_FATTO = 20
export const FIRMA_PAESE = 'paese'

export function motorePaese(): MotoreBanco {
  const gravita = new Map((CATALOGO as Catalogo).generi.map((g) => [g.id, g.gravita as Gravita]))
  const generi = Object.keys(FREQUENZE), pesi = generi.map((x) => FREQUENZE[x])
  for (const g of generi) if (!gravita.has(g)) throw new Error(`Il paese usa un genere fuori catalogo: ${g}`)
  let d: Dado = dado(0)
  let persone: string[] = []
  let famigliaDi = new Map<string, string[]>()
  let scritti = 0, conti = 0
  let ultimi: Fatto[] = []
  let giornale: Giornale | null = null
  const aCaso = () => persone[d.intero(0, persone.length - 1)]

  return {
    id: 'paese', nome: 'Paese di prova (carico)',
    prepara(_ctx, mondo, seme) {
      if (!mondo.giornale) throw new Error('Il paese scrive sul giornale condiviso del giro (mondo.giornale)')
      giornale = mondo.giornale
      d = dado(seme)
      persone = mondo.persone.map((p) => p.chiave)
      famigliaDi = new Map()
      for (const p of mondo.persone) famigliaDi.set(p.chiave, [])
      const perFam = new Map<string, string[]>()
      for (const p of mondo.persone) (perFam.get(p.famiglia) ?? perFam.set(p.famiglia, []).get(p.famiglia)!).push(p.chiave)
      for (const m of perFam.values()) for (const p of m) famigliaDi.set(p, m.filter((x) => x !== p))
      scritti = 0; ultimi = []
      conti = giornale.conti(FIRMA_PAESE).fatti
    },
    scatto(_ctx, s) {
      const nuovi: FattoNuovo[] = []
      for (let i = 0; i < Math.max(1, Math.round(persone.length / ABITANTI_PER_FATTO)); i++) {
        const genere = d.scegli(generi, pesi)
        const chi = aCaso()
        let a = aCaso()
        while (a === chi && persone.length > 1) a = aCaso()
        const testimoni = new Set<string>()
        for (let k = d.intero(0, 3); k > 0; k--) testimoni.add(aCaso())
        const parenti = famigliaDi.get(a) ?? []
        if (parenti.length && d.numero() < 0.5) testimoni.add(d.scegli(parenti))
        testimoni.delete(chi); testimoni.delete(a)
        nuovi.push({ genere, chi: [chi], a: [a], testimoni: [...testimoni], gravita: gravita.get(genere)!, segreto: SEGRETI.has(genere) && d.numero() < 0.5, quando: s.a, origine: 'banco', da: FIRMA_PAESE, dati: { scatto: s.numero } })
      }
      ultimi = giornale!.scriviTanti(nuovi)
      scritti += ultimi.length
    },
    sonde: () => [
      { id: 'carico', famiglia: 'conservazione', controlla: () => {
        const atteso = Math.max(1, Math.round(persone.length / ABITANTI_PER_FATTO))
        return ultimi.length === atteso ? null : `scritti ${ultimi.length} fatti invece di ${atteso}`
      } },
    ],
    stato: () => `${scritti}/${impronta(ultimi.map((f) => `${f.genere}:${f.chi}>${f.a}:${f.testimoni}`).join('|')).toString(16)}`,
    distribuzioni: () => ({ paese: { fatti: scritti, primaDelGiro: conti } }),
  }
}
