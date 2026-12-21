// SPOSTARSI CON WASD (Nico 22/12: «nei banchi vorrei spostarmi con wasd»), per ogni vista 3D dei banchi.
// W/S avanti e indietro dove guarda la camera (in piano), A/D di lato, Q/E giù e su, Maiusc più veloce. Si spostano
// insieme la camera e il punto attorno a cui gira (l'orbita resta com'è). La velocità segue la distanza dal punto
// guardato, così va bene sia per un anello sia per un drago. Tasti e velocità in impostazione (localStorage
// <chiave>.wasd: { velocita, veloce, tasti }). Non scatta mentre si scrive in un campo, né con Ctrl/Alt/Cmd premuti.
// Qui niente three: bastano oggetti con x, y, z.

export interface Punto3 { x: number; y: number; z: number }
export interface RegoleWasd {
  /** frazione della distanza camera-punto guardato percorsa in un secondo */
  velocita: number
  /** moltiplicatore con Maiusc */
  veloce: number
  /** i tasti (KeyboardEvent.code, uguale su tastiere italiane e inglesi) */
  tasti: { avanti: string; indietro: string; sinistra: string; destra: string; giu: string; su: string }
}
export const REGOLE_WASD: RegoleWasd = { velocita: 0.8, veloce: 3, tasti: { avanti: 'KeyW', indietro: 'KeyS', sinistra: 'KeyA', destra: 'KeyD', giu: 'KeyQ', su: 'KeyE' } }

export function regoleWasd (chiave: string): RegoleWasd {
  try { const r = JSON.parse(globalThis.localStorage?.getItem(chiave + '.wasd') ?? 'null'); if (r) return { ...REGOLE_WASD, ...r, tasti: { ...REGOLE_WASD.tasti, ...r.tasti } } } catch { /* valgono quelle di base */ }
  return REGOLE_WASD
}

/** Di quanto spostare camera e punto guardato in dt secondi con questi tasti premuti (asse Y in alto). */
export function passoWasd (premuti: Set<string>, camera: Punto3, guardato: Punto3, dt: number, r: RegoleWasd = REGOLE_WASD, veloce = false): Punto3 {
  const t = r.tasti, v = (n: string) => (premuti.has(n) ? 1 : 0)
  const av = v(t.avanti) - v(t.indietro), lato = v(t.destra) - v(t.sinistra), su = v(t.su) - v(t.giu)
  if (!av && !lato && !su) return { x: 0, y: 0, z: 0 }
  const dx = guardato.x - camera.x, dz = guardato.z - camera.z
  const dist = Math.max(0.05, Math.hypot(dx, guardato.y - camera.y, dz))
  const piano = Math.hypot(dx, dz) || 1
  const fx = dx / piano, fz = dz / piano            // avanti, in piano
  const rx = -fz, rz = fx                           // destra (Y in alto)
  const passo = dist * r.velocita * (veloce ? r.veloce : 1) * dt
  const n = Math.hypot(av, lato, su) || 1
  return { x: (fx * av + rx * lato) / n * passo, y: su / n * passo, z: (fz * av + rz * lato) / n * passo }
}

const scrive = () => {
  const a = document.activeElement as HTMLElement | null
  return !!a && (/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) || a.isContentEditable)
}

/**
 * Accende WASD su una vista: `camera` e `guardato` sono i Vector3 di three (camera.position e orbita.target),
 * `aggiorna` ridisegna (es. orbita.update()). `attiva` (facoltativo) dice se la vista è quella in uso.
 */
export function muoviConWasd (o: { chiave: string; camera: Punto3; guardato: Punto3; aggiorna: () => void; attiva?: () => boolean }) {
  const premuti = new Set<string>()
  let veloce = false, ultimo = 0, giro = 0
  const tutti = () => Object.values(regoleWasd(o.chiave).tasti)
  const avanti = (t: number) => {
    const dt = ultimo ? Math.min(0.1, (t - ultimo) / 1000) : 1 / 60; ultimo = t
    const d = passoWasd(premuti, o.camera, o.guardato, dt, regoleWasd(o.chiave), veloce)
    for (const p of [o.camera, o.guardato]) { p.x += d.x; p.y += d.y; p.z += d.z }
    o.aggiorna()
    giro = premuti.size ? requestAnimationFrame(avanti) : 0
    if (!giro) ultimo = 0
  }
  document.addEventListener('keydown', (e) => {
    veloce = e.shiftKey
    if (e.ctrlKey || e.altKey || e.metaKey || scrive() || (o.attiva && !o.attiva()) || !tutti().includes(e.code)) return
    e.preventDefault(); premuti.add(e.code)
    if (!giro) giro = requestAnimationFrame(avanti)
  })
  document.addEventListener('keyup', (e) => { veloce = e.shiftKey; premuti.delete(e.code) })
  window.addEventListener('blur', () => premuti.clear())
}
