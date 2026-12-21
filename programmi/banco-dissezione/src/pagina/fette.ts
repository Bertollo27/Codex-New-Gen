// LE FETTE (cantiere: Nico 19/12 15:22-17:16, 20/12 22:00): tre sezioni del modello attraverso il punto scelto, come in
// una TAC (di traverso all'osso, sagittale, frontale), interno pieno, punto al centro. Il punto si trascina dentro la
// fetta con la SENSIBILITÀ scelta (0,1-1, di base 0,5): Maiusc = 1:1, Alt = un quarto. Rotella = zoom 16/24/36 cm.
// «✂ Prendi» (Nico 21/12 00:59): il clic su una linea della fetta prende quello strato intero (src/colore/fetta.ts).
// Qui solo disegno e gesti: le sezioni le calcola src/scheletro/sezioni.ts.
import { anelli, pianiFette, taglia, triangoliVicini, type NomePiano } from '../scheletro/sezioni.ts'
import type { Xyz } from '../scheletro/forme.ts'
import type { Piano } from '../colore/fetta.ts'

const ZOOM = [0.08, 0.12, 0.18]
const PIANI: [NomePiano, string][] = [['trasversale', 'Trasversale'], ['sagittale', 'Sagittale'], ['frontale', 'Frontale']]
const CHIAVE_SENS = 'banco.sensFetta'

export const leggiSensibilita = () => { const v = Number(localStorage.getItem(CHIAVE_SENS)); return v >= 0.1 && v <= 1 ? v : 0.5 }

export class Fette {
  private mezzo = ZOOM[1]
  private sens = leggiSensibilita()
  private tele: Record<NomePiano, HTMLCanvasElement>
  private vicini: { c: Xyz; tri: Float32Array } | null = null
  private stato: { c: Xyz; asse: Xyz; altri: [string, Xyz][] } | null = null
  /** il punto trascinato: nuova posizione e se il gesto è finito */
  suSposta: (xyz: Xyz, fine: boolean) => void = () => {}
  /** «✂ Prendi»: il piano della fetta, il clic nel piano (metri) e quanto si può mancare la linea */
  suPrendi: (piano: Piano, clic: [number, number], tol: number, nome: NomePiano) => void = () => {}
  private prendi = false
  private triangoli: () => Float32Array
  private radice: HTMLElement

  constructor (radice: HTMLElement, triangoli: () => Float32Array) {
    this.radice = radice; this.triangoli = triangoli
    radice.innerHTML = `<div class="fette-testa"><b>Fette</b><label title="Quanto si muove il punto rispetto al mouse (Maiusc = 1:1, Alt = un quarto)">🖱 <input type="range" min="0.1" max="1" step="0.05"><span></span></label><button type="button" class="prendi" title="Clic su una linea della fetta: prende quello strato intero (lo segue di fetta in fetta) e lo porta nella scelta azzurra della fase Colore">✂ Prendi</button></div><div class="fette-viste"></div>`
    const sl = radice.querySelector('input')!, et = radice.querySelector('label span')!
    sl.value = String(this.sens); et.textContent = Math.round(this.sens * 100) + '%'
    sl.addEventListener('input', () => { this.sens = Number(sl.value); et.textContent = Math.round(this.sens * 100) + '%'; localStorage.setItem(CHIAVE_SENS, String(this.sens)) })
    const bp = radice.querySelector<HTMLButtonElement>('button.prendi')!
    bp.addEventListener('click', () => { this.prendi = !this.prendi; bp.classList.toggle('forte', this.prendi); radice.classList.toggle('prendi', this.prendi) })
    const viste = radice.querySelector('.fette-viste')!
    this.tele = Object.fromEntries(PIANI.map(([k, nome]) => {
      const f = document.createElement('figure'), c = document.createElement('canvas'), t = document.createElement('figcaption')
      c.width = c.height = 220; t.textContent = nome; f.append(c, t); viste.append(f); this.gesti(c, k)
      return [k, c]
    })) as Record<NomePiano, HTMLCanvasElement>
  }

  private gesti (c: HTMLCanvasElement, k: NomePiano) {
    let g: { x: number; y: number; inizio: Xyz } | null = null
    c.addEventListener('pointerdown', (e) => {
      if (!this.stato) return; e.preventDefault()
      if (this.prendi) {   // in modo «Prendi» il clic non sposta il punto
        const P = pianiFette(this.stato.asse)[k], r = c.getBoundingClientRect(), sc = r.width / (2 * this.mezzo)
        this.suPrendi({ o: [...this.stato.c], n: P.n, u: P.u, v: P.v }, [(e.clientX - r.left - r.width / 2) / sc, -(e.clientY - r.top - r.height / 2) / sc], 8 / sc, k)
        return
      }
      c.setPointerCapture(e.pointerId); g = { x: e.clientX, y: e.clientY, inizio: [...this.stato.c] }
    })
    const muovi = (e: PointerEvent, fine: boolean) => {
      if (!g || !this.stato) return
      const P = pianiFette(this.stato.asse)[k], r = c.getBoundingClientRect(), sc = r.width / (2 * this.mezzo)
      const f = e.shiftKey ? 1 : e.altKey ? this.sens / 4 : this.sens, du = (e.clientX - g.x) / sc * f, dv = -(e.clientY - g.y) / sc * f
      const x: Xyz = [0, 1, 2].map((i) => +(g!.inizio[i] + P.u[i] * du + P.v[i] * dv).toFixed(4)) as Xyz
      this.suSposta(x, fine)
      if (fine) g = null
    }
    c.addEventListener('pointermove', (e) => muovi(e, false))
    c.addEventListener('pointerup', (e) => muovi(e, true))
    c.addEventListener('pointercancel', (e) => muovi(e, true))
    c.addEventListener('wheel', (e) => { e.preventDefault(); const i = Math.max(0, Math.min(2, ZOOM.indexOf(this.mezzo) + (e.deltaY < 0 ? -1 : 1))); this.mezzo = ZOOM[i]; this.disegna() }, { passive: false })
  }

  /** Mostra le fette del punto c (asse dell'osso, altri punti vicini da segnare), o le nasconde. */
  mostra (s: { c: Xyz; asse: Xyz; altri: [string, Xyz][] } | null) {
    this.stato = s; this.radice.hidden = !s
    if (s) this.disegna()
  }

  private disegna () {
    const s = this.stato; if (!s) return
    // i triangoli vicini si tengono finché il punto resta entro 6 cm da dove sono stati presi
    if (!this.vicini || Math.hypot(s.c[0] - this.vicini.c[0], s.c[1] - this.vicini.c[1], s.c[2] - this.vicini.c[2]) > 0.06) this.vicini = { c: [...s.c], tri: triangoliVicini(this.triangoli(), s.c, 0.3) }
    const piani = pianiFette(s.asse)
    for (const [k] of PIANI) {
      const P = piani[k], c = this.tele[k], g = c.getContext('2d')!, W = c.width, sc = W / (2 * this.mezzo)
      const X = (u: number) => W / 2 + u * sc, Y = (v: number) => W / 2 - v * sc
      g.fillStyle = '#0b0d10'; g.fillRect(0, 0, W, W)
      g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1
      for (let q = -0.3; q <= 0.3001; q += 0.02) { g.beginPath(); g.moveTo(X(q), 0); g.lineTo(X(q), W); g.moveTo(0, Y(q)); g.lineTo(W, Y(q)); g.stroke() }
      const A = anelli(taglia(this.vicini.tri, s.c, P.n, P.u, P.v))
      g.beginPath()
      for (const a of A) { a.punti.forEach(([u, v], i) => (i ? g.lineTo(X(u), Y(v)) : g.moveTo(X(u), Y(v)))); if (a.chiuso) g.closePath() }
      g.fillStyle = 'rgba(214,166,74,.35)'; g.fill('evenodd'); g.strokeStyle = '#d6a64a'; g.lineWidth = 1.5; g.stroke()
      g.font = '11px system-ui'
      for (const [nome, p] of s.altri) {
        const d = [p[0] - s.c[0], p[1] - s.c[1], p[2] - s.c[2]], dn = d[0] * P.n[0] + d[1] * P.n[1] + d[2] * P.n[2]
        if (Math.abs(dn) > 0.03) continue
        const u = d[0] * P.u[0] + d[1] * P.u[1] + d[2] * P.u[2], v = d[0] * P.v[0] + d[1] * P.v[1] + d[2] * P.v[2]
        if (Math.abs(u) > this.mezzo || Math.abs(v) > this.mezzo) continue
        g.fillStyle = '#ffd166'; g.beginPath(); g.arc(X(u), Y(v), 4, 0, 7); g.fill(); g.fillText(nome, X(u) + 6, Y(v) - 6)
      }
      g.fillStyle = '#ff4d6d'; g.strokeStyle = '#fff'; g.lineWidth = 2; g.beginPath(); g.arc(W / 2, W / 2, 6, 0, 7); g.fill(); g.stroke()
      g.fillStyle = 'rgba(255,255,255,.55)'; g.textAlign = 'right'; g.fillText(P.su, W - 6, W - 8); g.textAlign = 'left'
      g.fillText(`${Math.round(this.mezzo * 200)} cm`, 6, W - 8)
    }
  }
}
