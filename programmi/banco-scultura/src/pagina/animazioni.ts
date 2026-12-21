// LE ANIMAZIONI DEI MODELLI (Nico 21/12, archetipi animabili): se un .glb porta animazioni (scheletro + clip), il
// banco le fa partire. Per ogni modello una tendina col «riposo» e le sue clip; in cima una tendina per farle partire
// tutte insieme, in sincronia (stessa clip su tutti i modelli che ce l'hanno). Solo nella vista: il file non cambia.
import * as THREE from 'three'
import { aOgniFotogramma } from './vista.ts'

interface Animato { mixer: THREE.AnimationMixer; clip: THREE.AnimationClip[]; azione?: THREE.AnimationAction; scelta: string }
const animati = new Map<string, Animato>()
const orologio = new THREE.Clock()
aOgniFotogramma(() => { const dt = Math.min(0.1, orologio.getDelta()); for (const a of animati.values()) a.mixer.update(dt) })

/** Dopo il caricamento: se il gruppo ha clip (messe da costruisci in userData.animazioni) prepara il suo mixer. */
export function preparaAnimazioni (codice: string, g: THREE.Group) {
  const clip = (g.userData.animazioni ?? []) as THREE.AnimationClip[]
  if (!clip.length) return
  animati.set(codice, { mixer: new THREE.AnimationMixer(g), clip, scelta: '' })
}
export function dimenticaAnimazioni (codice: string) { const a = animati.get(codice); if (a) { a.mixer.stopAllAction(); animati.delete(codice) } }

/** Fa partire una clip (vuoto = riposo). */
export function suona (codice: string, nome: string) {
  const a = animati.get(codice); if (!a) return
  a.azione?.stop(); a.azione = undefined; a.scelta = ''
  const c = a.clip.find((x) => x.name === nome); if (!c) return
  a.azione = a.mixer.clipAction(c); a.azione.reset().play(); a.scelta = nome
}
/** La stessa clip su tutti i modelli che ce l'hanno, partendo insieme dal primo fotogramma. */
let sceltaTutti = ''
export function suonaTutti (nome: string) { sceltaTutti = nome; for (const c of animati.keys()) suona(c, nome) }

const esc = (s: string) => s.replace(/[&<>"']/g, (x) => `&#${x.charCodeAt(0)};`)
/** La tendina di un modello (vuota se il modello non ha animazioni). */
export function tendina (codice: string) {
  const a = animati.get(codice); if (!a) return ''
  return `<label class="anim" title="Animazioni del modello (solo nella vista)">Animazione <select data-anim="${esc(codice)}"><option value="">riposo</option>${a.clip.map((c) => `<option ${c.name === a.scelta ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</select></label>`
}
/** La tendina per tutti, se almeno due modelli hanno animazioni. */
export function tendinaTutti () {
  if (animati.size < 2) return ''
  const nomi = [...new Set([...animati.values()].flatMap((a) => a.clip.map((c) => c.name)))]
  return `<li class="scultura"><label class="anim" title="Fa partire la stessa animazione su tutti i modelli del tavolo, insieme">Animazione per tutti <select data-anim-tutti><option value="">riposo</option>${nomi.map((n) => `<option ${n === sceltaTutti ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select></label></li>`
}
