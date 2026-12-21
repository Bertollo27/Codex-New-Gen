// IL DISEGNO DEGLI EFFETTI (effetto-ng/1): un piano con uno ShaderMaterial. Davanti al frammento del file la pagina
// mette le uniformi dichiarate (tempo, intensità, colori, parametri) e un preludio fisso di rumore, uguale per tutti:
//   float caso(vec2) · float rumore(vec2) · float fbm(vec2) (5 ottave) · vec2 polare(vec2 uv) (raggio, angolo 0..1)
import * as THREE from 'three'
import type { Effetto } from './forme.ts'

export const PRELUDIO = `
varying vec2 vUv;
float caso (vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }
float rumore (vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(caso(i), caso(i + vec2(1.0, 0.0)), u.x), mix(caso(i + vec2(0.0, 1.0)), caso(i + vec2(1.0, 1.0)), u.x), u.y); }
float fbm (vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { v += a * rumore(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; } return v; }
vec2 polare (vec2 uv) { vec2 d = uv - 0.5; return vec2(length(d) * 2.0, atan(d.y, d.x) / 6.2831853 + 0.5); }
`
const VERTICE = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }'

export interface Disegnato { gruppo: THREE.Group; materiale: THREE.ShaderMaterial; effetto: Effetto; lato: boolean }

export function frammento (e: Effetto) {
  const u = ['uniform float uTempo;', ...Object.keys(e.parametri).map((k) => `uniform float ${k};`), ...Object.keys(e.colori).map((k) => `uniform vec3 ${k};`)]
  return `${u.join('\n')}\n${PRELUDIO}\n${e.frammento}`
}

export function disegna (e: Effetto): Disegnato {
  const uniformi: Record<string, THREE.IUniform> = { uTempo: { value: 0 } }
  for (const [k, p] of Object.entries(e.parametri)) uniformi[k] = { value: p.valore }
  for (const [k, c] of Object.entries(e.colori)) uniformi[k] = { value: new THREE.Color(c) }
  const materiale = new THREE.ShaderMaterial({
    uniforms: uniformi, vertexShader: VERTICE, fragmentShader: frammento(e), transparent: true, depthWrite: false, side: THREE.DoubleSide,
    blending: e.fusione === 'somma' ? THREE.AdditiveBlending : THREE.NormalBlending,
  })
  const [l, a] = e.misura, geo = new THREE.PlaneGeometry(l, a)
  const piano = new THREE.Mesh(geo, materiale), gruppo = new THREE.Group()
  if (e.forma === 'terra') { piano.rotation.x = -Math.PI / 2; piano.position.y = 0.004 } else piano.position.y = a / 2
  piano.renderOrder = 3; gruppo.add(piano)
  return { gruppo, materiale, effetto: e, lato: e.forma === 'lato' }
}

/** A ogni fotogramma: il tempo, e i piani «lato» girati verso chi guarda (solo attorno all'asse in su). */
export function aggiorna (d: Disegnato, tempo: number, cam: THREE.Camera) {
  d.materiale.uniforms.uTempo.value = tempo
  if (d.lato) { const p = new THREE.Vector3(); d.gruppo.getWorldPosition(p); d.gruppo.rotation.y = Math.atan2(cam.position.x - p.x, cam.position.z - p.z) }
}
