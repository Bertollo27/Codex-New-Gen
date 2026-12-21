// IL DISEGNO DELLE PARTICELLE (particelle-ng/1) con three.quarks (MIT, Alchemist0823): un solo BatchedRenderer per la
// scena, un ParticleSystem per elemento. Le particelle vivono nel tempo (non si riavvolgono): la pausa le ferma, la
// barra del tempo no; «⏮» riparte da capo.
import * as THREE from 'three'
import { ApplyForce, BatchedRenderer, Bezier, ColorOverLife, ColorRange, ConeEmitter, ConstantValue, Gradient, IntervalValue, Noise, ParticleSystem, PiecewiseBezier, PointEmitter, RenderMode, SizeOverLife, SphereEmitter, Vector3 as QV3, Vector4 as QV4 } from 'three.quarks'
import type { Particelle } from '../laboratorio/particelle.ts'
import { scena } from './vista.ts'

export const motore = new BatchedRenderer(); scena.add(motore)

let tessitura: THREE.Texture | undefined
/** Un dischetto sfumato, disegnato una volta: la forma di ogni particella. */
function dischetto () {
  if (tessitura) return tessitura
  const c = document.createElement('canvas'); c.width = c.height = 64
  const g = c.getContext('2d')!, r = g.createRadialGradient(32, 32, 0, 32, 32, 32)
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.35, 'rgba(255,255,255,0.7)'); r.addColorStop(1, 'rgba(255,255,255,0)')
  g.fillStyle = r; g.fillRect(0, 0, 64, 64)
  tessitura = new THREE.CanvasTexture(c); return tessitura
}
const v4 = (hex: string, a = 1) => { const c = new THREE.Color(hex); return new QV4(c.r, c.g, c.b, a) }

export interface Disegnate { gruppo: THREE.Group; sistema: ParticleSystem; p: Particelle }

export function disegna (p: Particelle): Disegnate {
  const forma = p.forma.tipo === 'cono' ? new ConeEmitter({ radius: p.forma.raggio, angle: THREE.MathUtils.degToRad(p.forma.angolo) })
    : p.forma.tipo === 'sfera' ? new SphereEmitter({ radius: Math.max(0.001, p.forma.raggio) })
      // cerchio a terra: un disco che spara dritto in su (il CircleEmitter di three.quarks spara di lato, nel piano)
      : p.forma.tipo === 'cerchio' ? new ConeEmitter({ radius: Math.max(0.001, p.forma.raggio), angle: 0.001 }) : new PointEmitter()
  const iv = ([a, b]: [number, number]) => a === b ? new ConstantValue(a) : new IntervalValue(a, b)
  const comportamenti = []
  if (p.coloreNelTempo) comportamenti.push(new ColorOverLife(new Gradient(p.coloreNelTempo.map(([t, c]) => { const k = new THREE.Color(c); return [new QV3(k.r, k.g, k.b), t] as [QV3, number] }), p.coloreNelTempo.map(([t, , a]) => [a, t] as [number, number]))))
  if (p.misuraNelTempo) {
    const tt = p.misuraNelTempo
    comportamenti.push(new SizeOverLife(new PiecewiseBezier(tt.slice(1).map(([, f], i) => { const [t0, f0] = tt[i]; return [new Bezier(f0, f0 + (f - f0) / 3, f0 + 2 * (f - f0) / 3, f), t0] as [Bezier, number] }))))
  }
  if (p.gravita) comportamenti.push(new ApplyForce(new QV3(0, -1, 0), new ConstantValue(p.gravita)))
  if (p.rumore) comportamenti.push(new Noise(new ConstantValue(0.6), new ConstantValue(p.rumore * 0.15)))   // rumore 1 = ondeggiare leggero
  const sistema = new ParticleSystem({
    duration: p.durata, looping: true, shape: forma,
    startLife: iv(p.vita), startSpeed: iv(p.velocita), startSize: iv(p.misura),
    startColor: new ColorRange(v4(p.colore[0]), v4(p.colore[1])),
    emissionOverTime: new ConstantValue(p.emissione),
    emissionBursts: p.scoppi.map((s) => ({ time: s.t, count: new ConstantValue(s.quante), cycle: 1, interval: 0.01, probability: 1 })),
    behaviors: comportamenti, renderMode: RenderMode.BillBoard, worldSpace: true,
    material: new THREE.MeshBasicMaterial({ map: dischetto(), transparent: true, depthWrite: false, blending: p.fusione === 'somma' ? THREE.AdditiveBlending : THREE.NormalBlending }),
  })
  const gruppo = new THREE.Group(), e = sistema.emitter as unknown as THREE.Object3D
  e.rotation.x = -Math.PI / 2      // i coni di three.quarks sparano lungo +z: si girano verso l'alto
  e.position.y = p.altezza
  gruppo.add(e); motore.addSystem(sistema)
  return { gruppo, sistema, p }
}

export function togli (d: Disegnate) { motore.deleteSystem(d.sistema); d.sistema.dispose() }
export function daCapo (d: Disegnate) { d.sistema.restart() }
