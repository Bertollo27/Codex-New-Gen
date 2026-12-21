// LE MASSE DELLO SCULTORE nella pagina: elenco a sinistra, scheda con i cursori, maniglie sul modello.
import * as THREE from 'three'
import type { Massa, V3 } from '../forme/ricetta.ts'
import { prepara, type Preparata } from '../motore/masse.ts'
import { MISURE } from '../motore/ricette.ts'
import { S, $, cm, esc, trova } from './stato.ts'
import { imp } from './strumenti.ts'
import { aT, colora, ctr, daT, gruppo } from './vista.ts'
import { ricalcola, segnaModifica } from './lavoro.ts'

let parla: (id: string) => void = () => {}
export const suParla = (f: typeof parla) => { parla = f }

export function elencoMasse () {
  const gr: Record<string, Massa[]> = {}, colori = S.ric.gruppi ?? {}
  for (const m of S.ric.masse) (gr[m.gruppo ?? 'Masse'] ||= []).push(m)
  const voce = (m: Massa, colore: string, nota = '') => {
    const li = document.createElement('li'); li.dataset.id = m.id; li.classList.toggle('scelta', m.id === S.scelta)
    const i = document.createElement('i'); i.style.background = colore
    li.append(i, Object.assign(document.createElement('span'), { textContent: m.nome }), Object.assign(document.createElement('small'), { textContent: nota }))
    return li
  }
  const fuori: HTMLElement[] = []
  for (const [g, ms] of Object.entries(gr)) { fuori.push(Object.assign(document.createElement('h3'), { textContent: g })); for (const m of ms) fuori.push(voce(m, colori[g] ?? '#c9b49a', m.spenta ? 'spenta' : '')) }
  fuori.push(Object.assign(document.createElement('h3'), { textContent: 'Volumi di base' })); for (const m of S.ric.base) fuori.push(voce(m, '#c9b49a'))
  $('#masse').replaceChildren(...fuori)
}
$('#masse').addEventListener('click', (e) => { const li = (e.target as HTMLElement).closest('li'); if (li?.dataset.id) scegli(li.dataset.id) })

export function scegli (id: string | null) { S.scelta = S.scelta === id ? null : id; elencoMasse(); schedaMassa(); colora(!!imp.scegli.colori); disegnaManiglie() }

const riga = (nome: string, attr: string, min: number, max: number, passo: number, v: number, u: string) =>
  `<label class="riga"><span>${esc(nome)}</span><input type="range" ${attr} min="${min}" max="${max}" step="${passo}" value="${v}"><span>${esc(u)}</span></label>`
const cambiata = () => { segnaModifica(); void ricalcola() }

export function schedaMassa () {
  const m = S.scelta ? trova(S.scelta) : undefined, el = $('#scheda')
  if (!m) {
    const ar = S.ric.argilla ?? { passate: 0, forza: 0.6 }, k = S.ric.raccordo ?? 0.02
    el.innerHTML = '<h3>Ricetta intera</h3><p>Nessuna massa scelta: clicca un muscolo sul modello o nell\'elenco per le sue maniglie e misure. Qui sotto valgono per tutto il corpo.</p>'
      + riga('Raccordo con la base', 'data-r="raccordo"', 0.005, 0.05, 0.001, k, cm(k))
      + riga('Amalgama: passate', 'data-r="passate"', 0, 5, 1, ar.passate, String(ar.passate))
      + riga('Amalgama: forza', 'data-r="forza"', 0.1, 1, 0.05, ar.forza, String(ar.forza).replace('.', ','))
      + `<h3>Aggiungi una massa</h3><p>Nasce al centro della vista${S.ric.simmetrica === false ? '' : ' (sul lato sinistro: il destro è lo specchio)'}; poi la sposti e la misuri con le maniglie.</p>
        <div class="piede"><button type="button" data-nuova="ell">Ellissoide</button><button type="button" data-nuova="fuso">Fuso fra due attacchi</button><button type="button" data-nuova="caps">Capsula</button></div>`
    el.querySelectorAll<HTMLButtonElement>('button[data-nuova]').forEach((b) => b.addEventListener('click', () => aggiungiMassa(b.dataset.nuova as Massa['tipo'])))
    el.querySelectorAll<HTMLInputElement>('input[data-r]').forEach((inp) => inp.addEventListener('input', () => {
      const v = Number(inp.value), r = inp.dataset.r, a = S.ric.argilla ?? { passate: 0, forza: 0.6 }
      if (r === 'raccordo') { S.ric.raccordo = v; (inp.nextElementSibling as HTMLElement).textContent = cm(v) } else { S.ric.argilla = { ...a, [r!]: v }; (inp.nextElementSibling as HTMLElement).textContent = String(v).replace('.', ',') }
      cambiata()
    }))
    return
  }
  const base = S.ric.base.includes(m), righe = [...MISURE[m.tipo]]
  if (m.tipo !== 'caps') righe.push(['Rotondità', (x) => x.n ?? 2, (x, v) => { x.n = v }, 2, 4])
  righe.push(['Raccordo', (x) => x.k ?? (base ? 0.04 : 0.005), (x, v) => { x.k = v }, base ? 0.01 : 0.0005, base ? 0.08 : 0.03])
  const fmt = (nome: string, v: number) => nome === 'Rotondità' ? v.toFixed(1) : cm(v)
  el.innerHTML = `<h3>${esc(m.nome)}</h3><p>${base ? 'Volume di base' : esc(m.gruppo ?? '')}${m.famiglia ? ' · famiglia ' + esc(m.famiglia) : ''}. ${m.tipo === 'fuso' ? 'Maniglie: attacco A, attacco B, spessore.' : m.tipo === 'ell' ? 'Maniglie: centro, larghezza, altezza, spessore.' : 'Maniglie: attacchi A e B.'}</p>`
    + righe.map(([nome, get, , lo, hi], i) => riga(nome, `data-i="${i}"`, lo, hi, (hi - lo) / 200, get(m), fmt(nome, get(m)))).join('')
    + (base ? '' : `<label class="spunta"><input type="checkbox" id="netta" ${m.netta ? 'checked' : ''}> Passaggio netto: la passata d'amalgama non la tocca</label>`
      + `<div class="piede"><button type="button" id="spegni">${m.spenta ? 'Riaccendi' : 'Spegni'} la massa</button><button type="button" id="parla">Parla di questa massa</button></div>`)
  el.querySelectorAll<HTMLInputElement>('input[type=range]').forEach((inp) => inp.addEventListener('input', () => {
    const [nome, , set] = righe[Number(inp.dataset.i)]; set(m, Number(inp.value))
    ;(inp.nextElementSibling as HTMLElement).textContent = fmt(nome, Number(inp.value)); cambiata(); disegnaManiglie()
  }))
  el.querySelector('#netta')?.addEventListener('change', (e) => { m.netta = (e.target as HTMLInputElement).checked; cambiata() })
  el.querySelector('#spegni')?.addEventListener('click', () => { m.spenta = !m.spenta; elencoMasse(); schedaMassa(); cambiata() })
  el.querySelector('#parla')?.addEventListener('click', () => parla(m.id))
}

/** Una massa nuova al centro della vista, misure di partenza a misura del modello; diventa la massa scelta. */
function aggiungiMassa (tipo: Massa['tipo']) {
  const t = daT(ctr.target), g = S.ric.griglia, alto = g.n[2] * g.passo, s = Math.max(0.01, alto * 0.04)
  if (S.ric.simmetrica !== false && t[0] < 0) t[0] = -t[0]
  const ids = new Set([...S.ric.base, ...S.ric.masse].map((m) => m.id)); let n = S.ric.masse.length + 1; while (ids.has(`massa-${n}`)) n++
  const id = `massa-${n}`, nome = { ell: 'Ellissoide', fuso: 'Fuso', caps: 'Capsula' }[tipo] + ' ' + n, gr = Object.keys(S.ric.gruppi ?? {})[0] ?? 'Masse'
  const A: V3 = [t[0], t[1], t[2] - s * 2], B: V3 = [t[0], t[1], t[2] + s * 2]
  const m: Massa = tipo === 'ell' ? { id, nome, tipo, C: t, R: [s * 1.5, s, s * 2], gruppo: gr } : tipo === 'fuso' ? { id, nome, tipo, A, B, rw: s, rd: s * 0.6, gruppo: gr } : { id, nome, tipo, A, B, r: s * 0.7, gruppo: gr }
  S.ric.masse.push(m); S.scelta = id; elencoMasse(); schedaMassa(); cambiata(); disegnaManiglie()
}

// ---------- maniglie della massa scelta: gialle per attacchi e centro, azzurre per le misure
export const maniglie = gruppo()
const matG = new THREE.MeshBasicMaterial({ color: '#d6a64a', depthTest: false }), matA = new THREE.MeshBasicMaterial({ color: '#6fa8dc', depthTest: false })
const pallina = new THREE.SphereGeometry(0.009, 16, 12)
function puntiManiglia (m: Massa): [string, V3][] {
  if (m.tipo === 'fuso') { const q = prepara(m) as Preparata; return [['A', m.A!], ['B', m.B!], ['spessore', q.C.map((c, i) => c + q.S[1][i] * m.rd!) as V3]] }
  if (m.tipo === 'ell') { const C = m.C!, R = m.R!; return [['centro', C], ['larghezza', [C[0] + R[0], C[1], C[2]]], ['altezza', [C[0], C[1], C[2] + R[2]]], ['spessore', [C[0], C[1] - R[1], C[2]]]] }
  return [['A', m.A!], ['B', m.B!]]
}
export function disegnaManiglie () {
  maniglie.clear(); const m = S.scelta ? trova(S.scelta) : undefined
  if (!m || S.attrezzo !== 'scegli' || !imp.scegli.maniglie) return
  for (const [nome, p] of puntiManiglia(m)) {
    for (const s of [1, -1]) {
      if (s < 0 && Math.abs(p[0]) < 0.002) continue
      const o = new THREE.Mesh(pallina, s > 0 && (nome === 'A' || nome === 'B' || nome === 'centro') ? matG : matA)
      o.position.copy(aT(p[0] * s, p[1], p[2])); o.renderOrder = 6; o.userData = { nome, lato: s }; maniglie.add(o)
    }
  }
}
/** Sposta la maniglia «nome» di una massa di d (metri, già riportato sul lato sinistro). */
export function muoviManiglia (m: Massa, nome: string, d: V3) {
  const add = (p: V3) => { for (let i = 0; i < 3; i++) p[i] += d[i] }
  if (nome === 'A' || nome === 'B') add(m[nome]!)
  else if (nome === 'centro') { if (m.C) add(m.C); else { add(m.A!); add(m.B!) } } else if (m.tipo === 'ell') {
    const R = m.R!; if (nome === 'larghezza') R[0] = Math.max(0.006, R[0] + d[0]); else if (nome === 'altezza') R[2] = Math.max(0.006, R[2] + d[2]); else R[1] = Math.max(0.006, R[1] - d[1])
  } else if (nome === 'spessore' && m.tipo === 'fuso') { const q = prepara(m) as Preparata; m.rd = Math.max(0.005, m.rd! + d[0] * q.S[1][0] + d[1] * q.S[1][1] + d[2] * q.S[1][2]) }
}
