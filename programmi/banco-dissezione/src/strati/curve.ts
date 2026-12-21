// LE CURVE DI LIVELLO («isometriche», cantiere: Nico 20/12 02:05). Sul modello una linea ogni «passo» di distanza dal corpo
// (la bambola montata), più marcata ogni 5, e il colore che scorre con la distanza: fanno leggere raccordi, bombature e
// pieghe. Non sono una misura nuova: usano le distanze per punto della voce «strati», quindi non si salvano a parte.
// Funzioni pure: distanze per punto saldato in, distanze per angolo di triangolo, colori e programma per la scheda grafica fuori.
import { COLORE_STRATO, LONTANO, STRATI } from './strati.ts'

/** Passo fra due linee: da 1 a 10 mm, 3 mm di base come il cantiere. */
export const PASSO_CURVE = { min: 1, max: 10, base: 3 }
export const passoValido = (mm: number) => Number.isFinite(mm) && mm >= PASSO_CURVE.min && mm <= PASSO_CURVE.max ? mm : PASSO_CURVE.base

/** La distanza di ogni angolo di triangolo (3 per triangolo) da quella del suo punto saldato. */
export function distanzaAngoli (sald: Uint32Array, distanze: Float32Array): Float32Array {
  const out = new Float32Array(sald.length)
  for (let i = 0; i < sald.length; i++) out[i] = distanze[sald[i]]
  return out
}

/**
 * I nodi della rampa dei colori: il colore di ogni strato a metà della sua fascia. Miglioria sul cantiere: la rampa nasce
 * dalle stesse soglie degli strati, così una linea gialla è davvero nello strato aderente.
 */
export const NODI_RAMPA: { d: number; c: [number, number, number] }[] = STRATI.map((s, i) => {
  const lo = i ? STRATI[i - 1].max : STRATI[0].max - 0.01, hi = Number.isFinite(s.max) ? s.max : LONTANO
  return { d: i === STRATI.length - 1 ? hi : i === 0 ? lo : (lo + hi) / 2, c: COLORE_STRATO[s.id] }
})

/** Il colore della rampa a una distanza (lo stesso conto del programma grafico, per le prove). */
export function rampa (d: number): [number, number, number] {
  const N = NODI_RAMPA
  if (d <= N[0].d) return [...N[0].c]
  for (let i = 1; i < N.length; i++) if (d <= N[i].d) {
    const t = (d - N[i - 1].d) / (N[i].d - N[i - 1].d)
    return [0, 1, 2].map((k) => N[i - 1].c[k] + (N[i].c[k] - N[i - 1].c[k]) * t) as [number, number, number]
  }
  return [...N[N.length - 1].c]
}

const f = (x: number) => x.toFixed(4)
const v3 = (c: number[]) => `vec3(${c.map(f).join(',')})`
/** Il programma per la scheda grafica: rampa dai nodi, linea sottile ogni passo e marcata ogni 5, niente linee dove è lontano. */
export const VERTICE_CURVE = 'attribute float dist; varying float vD; varying vec3 vN; void main(){ vD = dist; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }'
export const FRAMMENTO_CURVE = `uniform float passo; uniform vec3 sole; varying float vD; varying vec3 vN;
vec3 rampa(float d){ vec3 c = ${v3(NODI_RAMPA[0].c)};
${NODI_RAMPA.slice(1).map((n, i) => `  c = mix(c, ${v3(n.c)}, clamp((d - ${f(NODI_RAMPA[i].d)}) / ${f(n.d - NODI_RAMPA[i].d)}, 0.0, 1.0));`).join('\n')}
  return c; }
void main(){ float k = vD / passo, fr = abs(fract(k - 0.5) - 0.5), w = fwidth(k); float lin = 1.0 - smoothstep(0.0, w * 1.4, fr);
  float mag = abs(mod(floor(k + 0.5), 5.0)) < 0.5 ? 1.0 : 0.0; vec3 c = rampa(vD) * (0.45 + 0.55 * abs(dot(normalize(vN), sole)));
  if (vD > ${f(LONTANO * 0.95)}) lin = 0.0; gl_FragColor = vec4(mix(c, vec3(0.06), lin * (0.5 + 0.45 * mag)), 1.0); }`
