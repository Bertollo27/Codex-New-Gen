// LE MANI (cantiere: Nico 19/12 17:17-17:46; «non serve che siano perfette per la prima versione»). Per ogni mano i punti
// della mano della bambola: centro del palmo, per ogni dito nocca, 2° e 3° giunto e punta. Sul modello si mettono dove li
// porta la bambola (proporzioni della sua mano, girata come l'avambraccio del modello, scala dall'avambraccio, attaccata
// al polso), poi Nico li sistema con gli attrezzi dello scheletro. Funzioni pure.
import * as THREE from 'three'
import { posaDaScheletro, type Rif, type Xyz } from './rif.ts'
import { DITA } from '../scheletro/mano.ts'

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
