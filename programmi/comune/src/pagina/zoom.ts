// ZOOM A BARRA (Nico 24/12: «vorrei avere lo zoom a barra»), per ogni vista 3D dei banchi.
// Una barra sottile e discreta sul lato destro della vista: in alto vicino, in basso lontano. Si muove insieme alla
// rotella (la barra segue la camera e la camera segue la barra). La scala è logaritmica e segue la grandezza del
// modello, così la stessa barra va bene per un anello e per un drago. Si avvicina sempre verso il punto guardato
// (il centro dell'orbita), tenendo la direzione da cui guardi. Regole in localStorage <chiave>.zoom: { vicino, lontano }
// (frazioni della grandezza del modello). Qui niente three: bastano oggetti con x, y, z.

import type { Punto3 } from './wasd.ts'

export interface RegoleZoom {
  /** distanza minima, in frazioni della grandezza del modello */
  vicino: number
  /** distanza massima, in frazioni della grandezza del modello */
  lontano: number
}
export const REGOLE_ZOOM: RegoleZoom = { vicino: 0.03, lontano: 6 }

export function regoleZoom (chiave: string): RegoleZoom {
  try { const r = JSON.parse(globalThis.localStorage?.getItem(chiave + '.zoom') ?? 'null'); if (r) return { ...REGOLE_ZOOM, ...r } } catch { /* valgono quelle di base */ }
  return REGOLE_ZOOM
}

/** La posizione della barra (0 = lontano, 1 = vicino) per una distanza, a scala logaritmica, fermata ai capi. */
export function barraDaDistanza (d: number, grandezza: number, r: RegoleZoom = REGOLE_ZOOM): number {
  const a = Math.log(grandezza * r.vicino), b = Math.log(grandezza * r.lontano)
  const v = (b - Math.log(Math.max(1e-9, d))) / (b - a)
  return Math.min(1, Math.max(0, v))
}

/** La distanza per una posizione della barra (0 = lontano, 1 = vicino). */
export function distanzaDaBarra (v: number, grandezza: number, r: RegoleZoom = REGOLE_ZOOM): number {
  const a = Math.log(grandezza * r.vicino), b = Math.log(grandezza * r.lontano)
  return Math.exp(b - Math.min(1, Math.max(0, v)) * (b - a))
}

/** La camera portata alla distanza d dal punto guardato, sulla stessa direzione (modifica camera). */
export function portaADistanza (camera: Punto3, guardato: Punto3, d: number) {
  const dx = camera.x - guardato.x, dy = camera.y - guardato.y, dz = camera.z - guardato.z
  const ora = Math.hypot(dx, dy, dz) || 1
  const k = d / ora
  camera.x = guardato.x + dx * k; camera.y = guardato.y + dy * k; camera.z = guardato.z + dz * k
}

/** IL PASSO DELLA ROTELLA (frazione della barra): uno scatto della rotella = sempre lo stesso passo, che il mouse giri
 *  piano o in fretta; un touchpad (tanti movimenti piccoli) va in proporzione, mai oltre lo scatto pieno. */
export const PASSO_ROTELLA = 0.04
export function passoRotella (deltaY: number, deltaMode = 0): number {
  if (!deltaY) return 0
  const scatto = deltaMode === 0 ? 100 : deltaMode === 1 ? 3 : 1   // pixel, righe, pagine
  return -Math.sign(deltaY) * PASSO_ROTELLA * Math.min(1, Math.abs(deltaY) / scatto)
}

let stileMesso = false
function mettiStile () {
  if (stileMesso || typeof document === 'undefined') return
  stileMesso = true
  // foglio costruito da codice: la regola style-src 'self' delle pagine scarta i <style> scritti dentro
  const s = new CSSStyleSheet()
  s.replaceSync(`
.barra-zoom{position:absolute;right:10px;top:50%;transform:translateY(-50%);display:flex;flex-direction:column;align-items:center;gap:4px;z-index:5;opacity:.45;transition:opacity .15s;user-select:none;touch-action:none}
.barra-zoom:hover,.barra-zoom.tiene{opacity:1}
.barra-zoom>span{font:600 13px/1 system-ui,sans-serif;color:#d8dbe2;cursor:pointer;padding:2px 4px}
.barra-zoom>.binario{position:relative;width:16px;height:170px;cursor:pointer}
.barra-zoom>.binario::before{content:'';position:absolute;left:7px;top:0;bottom:0;width:2px;border-radius:1px;background:#8a8f9c}
.barra-zoom .pomello{position:absolute;left:2px;width:12px;height:12px;margin-top:-6px;border-radius:50%;background:#e9ecf2;box-shadow:0 0 0 2px #15171c}`)
  document.adoptedStyleSheets = [...document.adoptedStyleSheets, s]
}

/**
 * Mette la barra nel contenitore della vista (che deve avere position relative o absolute).
 * `camera` e `guardato` sono i Vector3 di three (camera.position e orbita.target), `aggiorna` ridisegna
 * (es. orbita.update()), `grandezza` dice quanto è grande il modello ora (il lato più lungo del riquadro),
 * `ascolta` registra una funzione da chiamare quando la camera cambia (meglio dopo ogni disegno della vista, così la
 * barra segue anche gli spostamenti fatti dal programma, come l'inquadratura; basta l'evento 'change' dell'orbita).
 * Restituisce `segui()`, da chiamare quando cambia il modello.
 */
export function barraZoom (o: { contenitore: HTMLElement; chiave: string; camera: Punto3; guardato: Punto3; aggiorna: () => void; grandezza: () => number; ascolta: (f: () => void) => void; rotella?: HTMLElement }) {
  mettiStile()
  const barra = document.createElement('div'); barra.className = 'barra-zoom'
  barra.title = 'Zoom: in alto vicino, in basso lontano (va insieme alla rotella)'
  const piu = document.createElement('span'); piu.textContent = '+'; piu.title = 'Più vicino'
  const meno = document.createElement('span'); meno.textContent = '−'; meno.title = 'Più lontano'
  const binario = document.createElement('div'); binario.className = 'binario'
  const pomello = document.createElement('div'); pomello.className = 'pomello'
  binario.append(pomello); barra.append(piu, binario, meno); o.contenitore.append(barra)
  // la grandezza si rilegge al più ogni mezzo secondo: per alcuni banchi misurare la scena costa
  let gValore = 1, gQuando = -Infinity
  const g = () => { const ora = performance.now(); if (ora - gQuando > 500) { gValore = Math.max(1e-6, o.grandezza() || 1); gQuando = ora } return gValore }
  const dist = () => Math.hypot(o.camera.x - o.guardato.x, o.camera.y - o.guardato.y, o.camera.z - o.guardato.z)
  let muovo = false
  const segui = () => { if (!muovo) pomello.style.top = `${(1 - barraDaDistanza(dist(), g(), regoleZoom(o.chiave))) * 100}%` }
  const vai = (v: number) => {
    muovo = true
    portaADistanza(o.camera, o.guardato, distanzaDaBarra(v, g(), regoleZoom(o.chiave))); o.aggiorna()
    muovo = false
    pomello.style.top = `${(1 - Math.min(1, Math.max(0, v))) * 100}%`
  }
  const daMouse = (e: PointerEvent) => { const r = binario.getBoundingClientRect(); vai(1 - (e.clientY - r.top) / r.height) }
  binario.addEventListener('pointerdown', (e) => { e.preventDefault(); binario.setPointerCapture(e.pointerId); barra.classList.add('tiene'); daMouse(e) })
  binario.addEventListener('pointermove', (e) => { if (binario.hasPointerCapture(e.pointerId)) daMouse(e) })
  binario.addEventListener('pointerup', (e) => { binario.releasePointerCapture(e.pointerId); barra.classList.remove('tiene') })
  const passo = (s: number) => vai(barraDaDistanza(dist(), g(), regoleZoom(o.chiave)) + s)
  piu.addEventListener('click', () => passo(0.08)); meno.addEventListener('click', () => passo(-0.08))
  // la rotella sopra la barra fa lo zoom come sul modello
  barra.addEventListener('wheel', (e) => { e.preventDefault(); passo(passoRotella(e.deltaY, e.deltaMode)) }, { passive: false })
  // LA ROTELLA SULLA VISTA (Nico 24/12: «lo zoom con la rotella diventa più o meno veloce, lo vorrei sempre alla velocità
  // massima»): con `rotella` la vista usa lo stesso passo fisso della barra; chi chiama spegne lo zoom dell'orbita
  o.rotella?.addEventListener('wheel', (e) => { if (e.ctrlKey || e.altKey || e.metaKey) return; e.preventDefault(); passo(passoRotella(e.deltaY, e.deltaMode)) }, { passive: false })
  o.ascolta(segui); segui()
  return { segui }
}
