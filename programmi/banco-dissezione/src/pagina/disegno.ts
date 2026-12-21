// IL DISEGNO DI RIFERIMENTO (Nico 21/12 06:37): una bambola disegnata che sta a lato in ogni schermata e fa da filo
// conduttore. Nello Scheletro si accendono solo i punti della schermata aperta (tronco, braccia, gambe, una mano): si
// sceglie il punto sul disegno e lo si piazza col clic sul modello. Le mani si fanno qui, senza tutto schermo.
// Solo disegno: i punti veri e i salvataggi restano del pannello dello scheletro.
import type { Scheletro } from '../scheletro/forme.ts'
import { DITA, PARTI_DITO } from '../scheletro/mano.ts'
import { NOMI } from './scheletro.ts'

export type Schermata = 'tronco' | 'braccia' | 'gambe' | 'manoS' | 'manoD'
export const SCHERMATE: [Schermata, string][] = [['tronco', 'Tronco'], ['braccia', 'Braccia'], ['gambe', 'Gambe'], ['manoS', 'Mano sx'], ['manoD', 'Mano dx']]

/** Dove sta ogni punto sul disegno della bambola vista di fronte (200 × 400): la sinistra del modello è a destra. */
const CORPO: Record<string, [number, number, Schermata]> = {
  cima: [100, 10, 'tronco'], testa: [100, 28, 'tronco'], naso: [100, 44, 'tronco'],
}
for (const [l, x] of [['_S', 1], ['_D', -1]] as const) {
  const m = (v: number) => 100 + x * (v - 100)
  Object.assign(CORPO, {
    ['spalla' + l]: [m(130), 76, 'braccia'], ['gomito' + l]: [m(145), 135, 'braccia'], ['polso' + l]: [m(156), 186, 'braccia'],
    ['anca' + l]: [m(112), 174, 'gambe'], ['ginocchio' + l]: [m(116), 270, 'gambe'], ['caviglia' + l]: [m(120), 356, 'gambe'],
    ['collopiede' + l]: [m(126), 366, 'gambe'], ['punta' + l]: [m(136), 378, 'gambe'],
  })
}
/** La mano ingrandita (160 × 200), dita in giù, pollice verso il corpo: per la mano sx il corpo è a sinistra del disegno. */
function mano (l: '_S' | '_D'): Record<string, [number, number]> {
  const m = (v: number) => (l === '_S' ? v : 160 - v)
  const p: Record<string, [number, number]> = { ['polso' + l]: [m(80), 12], ['palmo' + l]: [m(80), 58] }
  const dita: Record<string, [number, number][]> = {
    pollice: [[52, 70], [38, 92], [29, 110], [23, 126]], indice: [[60, 98], [58, 126], [57, 148], [56, 166]],
    medio: [[78, 100], [78, 130], [78, 154], [78, 174]], anulare: [[96, 98], [97, 126], [98, 148], [99, 164]], mignolo: [[112, 94], [116, 116], [119, 132], [121, 146]],
  }
  for (const d of DITA) PARTI_DITO.forEach((parte, i) => { const [x, y] = dita[d][i]; p[`${parte}_${d}${l}`] = [m(x), y] })
  return p
}
const MANO = { _S: mano('_S'), _D: mano('_D') }
const NS = 'http://www.w3.org/2000/svg'
/** I riquadri delle sette zone del corpo sul disegno (x, y, larghezza, altezza): la sinistra del modello è a destra. */
const RIQUADRI: Record<string, [number, number, number, number]> = {
  testa: [76, 4, 48, 52], busto: [66, 58, 68, 116], braccio_sx: [128, 66, 36, 118], braccio_dx: [36, 66, 36, 118],
  mano_sx: [144, 184, 24, 32], mano_dx: [32, 184, 24, 32], gambe: [62, 172, 76, 212],
}

export class DisegnoRiferimento {
  schermata: Schermata = (localStorage.getItem('banco.schermata') as Schermata) || 'tronco'
  /** acceso solo nel passo Scheletro: negli altri passi il disegno resta senza punti */
  conPunti = false
  /** ZONE E PEZZI: le zone del corpo col loro stato (null = il disegno non mostra zone) */
  zone: { nome: string; stato: 'vuota' | 'rivedere' | 'confermata'; pezzi: number; scelta: boolean }[] | null = null
  suZona: (nome: string) => void = () => {}
  suZonaInPiu: (nome: string) => void = () => {}
  /** chi ascolta: un punto scelto sul disegno, una schermata aperta */
  suPunto: (k: string) => void = () => {}
  suSchermata: (s: Schermata) => void = () => {}
  private sk: Scheletro | null = null
  private scelto: string | null = null
  private el: HTMLElement

  constructor (el: HTMLElement) { this.el = el; this.disegna() }

  /** I punti di una schermata, nell'ordine in cui si piazzano. */
  static puntiDi (s: Schermata): string[] {
    if (s === 'manoS' || s === 'manoD') return Object.keys(MANO[s === 'manoS' ? '_S' : '_D']).slice(1)
    return Object.entries(CORPO).filter(([, v]) => v[2] === s).map(([k]) => k)
  }

  aggiorna (sk: Scheletro | null, scelto: string | null) { this.sk = sk; this.scelto = scelto; this.disegna() }
  apri (s: Schermata) { this.schermata = s; localStorage.setItem('banco.schermata', s); this.disegna(); this.suSchermata(s) }

  /** fatto = segnato a mano o ritoccato: è passato sotto gli occhi di Nico */
  private fatto (k: string) { const p = this.sk?.punti[k]; return !!p && (p.ritoccato || !!p.segnato) }

  private disegna () {
    const conMano = this.conPunti && (this.schermata === 'manoS' || this.schermata === 'manoD')
    const testa = document.createElement('div'); testa.className = 'schermate'
    if (this.conPunti) {
      for (const [s, nome] of SCHERMATE) {
        const b = document.createElement('button'), tutti = DisegnoRiferimento.puntiDi(s), fatti = tutti.filter((k) => this.fatto(k)).length
        b.type = 'button'; b.textContent = `${nome} `; b.classList.toggle('forte', s === this.schermata)
        const c = document.createElement('small'); c.textContent = `${fatti}/${tutti.length}`; c.classList.toggle('finito', fatti === tutti.length); b.append(c)
        b.title = `${fatti} punti su ${tutti.length} sistemati da te`; b.addEventListener('click', () => this.apri(s)); testa.append(b)
      }
    }
    const corpo = this.svg(200, 400, conMano ? 'bambola piccola' : 'bambola')
    corpo.innerHTML = '<g class="linea"><circle cx="100" cy="28" r="20"/><path d="M70 70 Q100 62 130 70 L122 170 Q100 178 78 170 Z"/>' +
      '<path d="M70 76 L55 135 L44 186"/><path d="M130 76 L145 135 L156 186"/><path d="M88 172 L84 270 L80 356 L64 378"/><path d="M112 172 L116 270 L120 356 L136 378"/>' +
      '<path d="M38 188h12v14h-12zM39 202v10M42 202v12M45 202v13M48 202v12"/><path d="M150 188h12v14h-12zM161 202v10M158 202v12M155 202v13M152 202v12"/></g>'
    if (conMano) { const x = this.schermata === 'manoS' ? 156 : 44; this.cerchio(corpo, x, 198, 18, 'alone') }
    const parti: Node[] = [testa, corpo]
    if (this.conPunti && !conMano) for (const k of DisegnoRiferimento.puntiDi(this.schermata)) this.punto(corpo, k, CORPO[k][0], CORPO[k][1], 7)
    const extra = document.createElement('div'); extra.className = 'extra'
    if (this.zone) {
      for (const z of this.zone) {
        const r = RIQUADRI[z.nome], tit = `${z.nome.replace(/_/g, ' ')}: ${z.stato === 'confermata' ? 'confermata' : z.stato === 'rivedere' ? `${z.pezzi} pezzi da rivedere` : 'nessun pezzo'}`
        if (r) {
          const q = document.createElementNS(NS, 'rect'); q.setAttribute('x', String(r[0])); q.setAttribute('y', String(r[1])); q.setAttribute('width', String(r[2])); q.setAttribute('height', String(r[3]))
          q.setAttribute('class', `zona ${z.stato}${z.scelta ? ' scelta' : ''}`); q.setAttribute('tabindex', '0'); q.setAttribute('role', 'button')
          const t = document.createElementNS(NS, 'title'); t.textContent = tit; q.append(t)
          q.addEventListener('click', () => this.suZona(z.nome)); q.addEventListener('keydown', (e) => { if ((e as KeyboardEvent).key === 'Enter') this.suZona(z.nome) })
          corpo.append(q)
        } else {
          const b = document.createElement('button'); b.type = 'button'; b.textContent = z.nome.replace(/_/g, ' '); b.title = tit
          b.className = `${z.stato}${z.scelta ? ' scelta' : ''}`; b.addEventListener('click', () => this.suZona(z.nome)); extra.append(b)
        }
      }
      const piu = document.createElement('button'); piu.type = 'button'; piu.textContent = '+ Zona in più'; piu.title = 'Una zona oltre alle sette del corpo (mantello, arma…)'
      const nome = document.createElement('input'); nome.type = 'text'; nome.placeholder = 'nome (mantello, arma…)'; nome.hidden = true; nome.maxLength = 40
      piu.addEventListener('click', () => { nome.hidden = false; nome.focus() })
      nome.addEventListener('keydown', (e) => { if (e.key === 'Enter' && nome.value.trim()) this.suZonaInPiu(nome.value); if (e.key === 'Escape') nome.hidden = true })
      extra.append(piu, nome); parti.push(extra)
    }
    if (conMano) {
      const l = this.schermata === 'manoS' ? '_S' : '_D', P = MANO[l], g = this.svg(160, 200, 'mano')
      const ossa: [string, string][] = [['polso' + l, 'palmo' + l]]
      for (const d of DITA) { const k = PARTI_DITO.map((p) => `${p}_${d}${l}`); ossa.push(['palmo' + l, k[0]], [k[0], k[1]], [k[1], k[2]], [k[2], k[3]]) }
      const linee = document.createElementNS(NS, 'path'); linee.setAttribute('class', 'linea'); linee.setAttribute('d', ossa.map(([a, b]) => `M${P[a][0]} ${P[a][1]}L${P[b][0]} ${P[b][1]}`).join(''))
      g.append(linee)
      for (const k of DisegnoRiferimento.puntiDi(this.schermata)) this.punto(g, k, P[k][0], P[k][1], 6)
      parti.push(g)
    }
    const nota = document.createElement('p'); nota.className = 'tenue piccolo'
    nota.textContent = this.zone ? 'Scegli una zona: il modello mostra solo i suoi pezzi.' : !this.conPunti ? '' : !this.sk ? 'Lo scheletro arriva dalle foto del modello.' : this.scelto
      ? 'Clicca sul modello dove sta il punto. Doppio clic sul modello per avvicinarti.'
      : 'Scegli un punto sul disegno.'
    const legenda = document.createElement('div'); legenda.className = 'legenda'
    if (this.zone) for (const [c, t] of [['vuota', 'senza pezzi'], ['rivedere', 'da rivedere'], ['confermata', 'confermata']]) { const s = document.createElement('span'), i = document.createElement('i'); i.className = c; s.append(i, t); legenda.append(s) }
    if (this.conPunti) for (const [c, t] of [['da-fare', 'da guardare'], ['fatto', 'sistemato'], ['manca', 'manca']]) { const s = document.createElement('span'), i = document.createElement('i'); i.className = c; s.append(i, t); legenda.append(s) }
    this.el.replaceChildren(...parti, legenda, nota)
  }

  private svg (w: number, h: number, classe: string) { const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', `0 0 ${w} ${h}`); s.setAttribute('class', classe); return s }
  private cerchio (s: SVGElement, x: number, y: number, r: number, classe: string) { const c = document.createElementNS(NS, 'circle'); c.setAttribute('cx', String(x)); c.setAttribute('cy', String(y)); c.setAttribute('r', String(r)); c.setAttribute('class', classe); s.append(c); return c }

  private punto (s: SVGElement, k: string, x: number, y: number, r: number) {
    const c = this.cerchio(s, x, y, r, !this.sk?.punti[k] ? 'punto manca' : this.fatto(k) ? 'punto fatto' : 'punto da-fare')
    if (k === this.scelto) c.classList.add('scelto')
    const t = document.createElementNS(NS, 'title'); t.textContent = NOMI[k] ?? k; c.append(t)
    c.setAttribute('tabindex', '0'); c.setAttribute('role', 'button')
    c.addEventListener('click', () => this.suPunto(k))
    c.addEventListener('keydown', (e) => { if ((e as KeyboardEvent).key === 'Enter') this.suPunto(k) })
  }
}
