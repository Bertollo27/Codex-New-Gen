// LE MANI (cantiere: Nico 19/12 17:17-17:46; «non serve che siano perfette per la prima versione»). Per ogni mano i punti
// della mano della bambola: centro del palmo, per ogni dito nocca, 2° e 3° giunto e punta. Sul modello si mettono dove li
// porta la bambola (proporzioni della sua mano, girata come l'avambraccio del modello, scala dall'avambraccio, attaccata
// al polso), poi Nico li sistema con gli attrezzi dello scheletro. Funzioni pure.
import * as THREE from 'three'
import { posaDaScheletro, telaio, type Rif, type Xyz } from './rif.ts'
import { DITA, PARTI_DITO } from '../scheletro/mano.ts'

/** I punti della mano della bambola a riposo (l = '_S' o '_D'), nelle coordinate del Banco. */
export function puntiManoRif (r: Rif, l: string): Record<string, Xyz> | null {
  const pz = (n: string) => r.pezzi.find((p) => p.nome === n + l), palmo = pz('palmo'), P: Record<string, Xyz> = {}
  if (!palmo) return null
  P['palmo' + l] = palmo.c
  for (const d of DITA) {
    const nc = pz(`${d}_nocca`), pu = pz(`${d}_3`) ?? pz(`${d}_2`); if (!nc) continue
    P[`nocca_${d}${l}`] = nc.c
    const g2 = r.giuntoDi[`${d}_2${l}`], g3 = r.giuntoDi[`${d}_3${l}`]
    if (g2) P[`giunto2_${d}${l}`] = g2
    if (g3) P[`giunto3_${d}${l}`] = g3
    // la punta: il vertice dell'ultima falange più lontano dalla nocca
    if (pu) { let best: Xyz = pu.c, bd = -1; for (let i = 0; i < pu.pos.length; i += 3) { const v: Xyz = [pu.pos[i], pu.pos[i + 1], pu.pos[i + 2]], dd = Math.hypot(v[0] - nc.c[0], v[1] - nc.c[1], v[2] - nc.c[2]); if (dd > bd) { bd = dd; best = v } } P[`apice_${d}${l}`] = best }
  }
  return P
}

const V3 = (a: Xyz) => new THREE.Vector3().fromArray(a)

/**
 * La mano della bambola portata sul modello: girata come la mano (o l'avambraccio) della posa dello scheletro, scalata
 * con l'avambraccio del modello rispetto a quello della bambola, col polso sul polso. Null se mancano polso o gomito.
 */
export function stimaMano (r: Rif, R: Record<string, Xyz>, M: Record<string, Xyz>, l: string): Record<string, Xyz> | null {
  const H = puntiManoRif(r, l); if (!H || !M['polso' + l] || !M['gomito' + l] || !R['polso' + l] || !R['gomito' + l]) return null
  const rd = V3(R['polso' + l]).sub(V3(R['gomito' + l])), md = V3(M['polso' + l]).sub(V3(M['gomito' + l])), s = md.length() / Math.max(1e-6, rd.length())
  const tutti = ['anca_S', 'anca_D', 'spalla_S', 'spalla_D'].every((k) => M[k])
  const q = tutti ? posaDaScheletro(r, R, M)['mano' + l] : new THREE.Quaternion().setFromUnitVectors(rd.clone().normalize(), md.clone().normalize())
  const o = V3(M['polso' + l]), r0 = V3(R['polso' + l])
  return Object.fromEntries(Object.entries(H).map(([k, p]) => [k, V3(p).sub(r0).multiplyScalar(s).applyQuaternion(q).add(o).toArray().map((v) => +v.toFixed(4)) as Xyz]))
}

/** La rotazione della mano dai suoi punti: telaio nocca del mignolo → dell'indice, palmo → nocca del medio. */
export function qManoDaiPunti (H: Record<string, Xyz>, M: Record<string, Xyz>, l: string): THREE.Quaternion | null {
  const k = ['nocca_indice', 'nocca_mignolo', 'nocca_medio', 'palmo'].map((x) => x + l)
  if (!k.every((x) => M[x] && H[x])) return null
  const f = (P: Record<string, Xyz>) => telaio(V3(P[k[0]]).sub(V3(P[k[1]])), V3(P[k[2]]).sub(V3(P[k[3]])))
  return f(M).multiply(f(H).invert())
}

/** Come mettere un pezzo della mano dentro il suo gruppo: rotazione e posizione della maglia (coordinate a riposo dal perno). */
export interface Falange { q: THREE.Quaternion; p: THREE.Vector3 }

/**
 * Le dita della bambola sui punti della mano del modello (prima versione, Nico: «non serve che siano perfette»): ogni
 * falange gira attorno al suo giunto verso il prossimo punto noto del dito (2° giunto, 3° giunto, punta), a catena dalla
 * nocca del modello. Come il «pollice libero» del cantiere, per tutte le dita; senza limiti dei giunti per ora.
 * mondoALocale porta un punto del mondo nelle coordinate a riposo del gruppo della mano. Per nome del pezzo.
 */
export function ditaDaiPunti (r: Rif, l: string, M: Record<string, Xyz>, mondoALocale: (x: Xyz) => THREE.Vector3): Record<string, Falange> {
  const H = puntiManoRif(r, l), perno = V3(r.gruppi['mano' + l].perno), out: Record<string, Falange> = {}
  if (!H) return out
  const metti = (nome: string, q: THREE.Quaternion, Jr: THREE.Vector3, Nn: THREE.Vector3) => { out[nome] = { q, p: Nn.clone().sub(perno).sub(Jr.clone().applyQuaternion(q)) } }
  for (const d of DITA) {
    const R = (p: string) => H[`${p}_${d}${l}`], P = (p: string) => M[`${p}_${d}${l}`]
    if (!R('nocca') || !R('giunto2') || !R('giunto3') || !R('apice') || !P('nocca')) continue
    const J = PARTI_DITO.map((p) => V3(R(p))), T = PARTI_DITO.map((p) => (P(p) ? mondoALocale(P(p)) : null))
    if (!T.slice(1).some(Boolean)) continue
    const N = [T[0]!], Q: THREE.Quaternion[] = []
    for (let i = 0; i < 3; i++) {
      let k = i + 1; while (k < 3 && !T[k]) k++
      const q = T[k] ? new THREE.Quaternion().setFromUnitVectors(J[k].clone().sub(J[i]).normalize(), T[k]!.clone().sub(N[i]).normalize()) : (Q[i - 1] ?? new THREE.Quaternion()).clone()
      Q.push(q); N.push(N[i].clone().add(J[i + 1].clone().sub(J[i]).applyQuaternion(q)))
    }
    metti(`${d}_nocca${l}`, Q[0], J[0], N[0]); metti(`${d}_1${l}`, Q[0], J[0], N[0]); metti(`${d}_2${l}`, Q[1], J[1], N[1]); metti(`${d}_3${l}`, Q[2], J[2], N[2])
  }
  return out
}
