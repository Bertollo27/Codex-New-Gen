// LA CHAT CON LO SCULTORE: messaggi con puntina o freccia sul modello, risposte delle regole (proposte da tenere o
// annullare) e passaggio a Claude. Tutto si salva nel programma; qui si disegna e basta.
import * as THREE from 'three'
import type { Messaggio } from '../forme/ricetta.ts'
import { S, $, esc, trova } from './stato.ts'
import { aT, ctr, gruppo } from './vista.ts'
import { azione } from './chiamate.ts'
import { imp } from './strumenti.ts'
import { TAVOLO } from './tavolo.ts'
import { mostraAvvisi, type AvvisoVisto } from '../../../comune/src/pagina/avvisi.ts'

let ricarica: (apri?: number) => Promise<void> = async () => {}
let salvaSeServe: () => Promise<boolean> = async () => true
/** Chi riapre la scultura dopo una risposta (pagina.ts) e chi salva le modifiche in corso prima di scrivere. */
export function collegaChat (r: typeof ricarica, s: typeof salvaSeServe) { ricarica = r; salvaSeServe = s }

const nomi = (ids?: string[]) => (ids ?? []).map((id) => trova(id)?.nome ?? (/^MOD-\d{4} /.test(id) ? id.slice(9) : undefined)).filter(Boolean).join(', ')
const ora = (s: string) => { const d = new Date(s); return Number.isNaN(d.getTime()) ? '' : d.toLocaleString('it-IT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) }
const CHI: Record<string, string> = { nico: 'Tu', claude: 'Claude', regole: 'Scultore (regole)' }

export function mostraAllegato () {
  const a = S.allegato, b = $('#allegato'); b.hidden = !a
  if (a) b.textContent = (a.freccia ? 'Freccia da ' : a.punto ? 'Puntina su ' : 'Su ') + (nomi(a.masse) || 'volume di base') + ' ✕'
}
$('#allegato').addEventListener('click', () => { S.allegato = null; mostraAllegato(); disegnaSegni() })
export function parlaDi (id: string) { S.allegato = { masse: [id] }; mostraAllegato(); $('#testo').focus() }

/** Lo stato degli avvisi a Claude delle note di questo tavolo (base comune): in attesa, inviata, letta, risposta. */
export async function aggiornaAvvisi () {
  const r = await azione<{ acceso: boolean; note: AvvisoVisto[] }>('tavolo.avvisi', { tavolo: TAVOLO }); if (!r) return
  mostraAvvisi($('#avvisi'), r.note.slice(-5), r.acceso)
}
setInterval(() => void aggiornaAvvisi(), 30_000)

/** Senza scultura aperta la chat è quella del tavolo. */
export async function chatDelTavolo () { S.chat = await azione<Messaggio[]>('tavolo.chat', { tavolo: TAVOLO }) ?? []; disegnaChat(); disegnaSegni(); void aggiornaAvvisi() }

export function disegnaChat () {
  const box = $('#msg')
  box.innerHTML = S.chat.length ? S.chat.map((m) => `<div class="m ${esc(m.chi)}" data-id="${esc(m.id)}"><div class="t"><span>${esc(CHI[m.chi])}${m.pin ? ` <span class="pin">${m.pin}</span>` : ''}</span><span>${esc(ora(m.quando))}${m.versione ? ' · v' + m.versione : ''}</span></div>`
    + `<div>${esc(m.testo)}</div>` + (m.masse?.length && m.chi === 'nico' ? `<ul><li>${esc(nomi(m.masse))}</li></ul>` : '')
    + (m.lista?.length ? `<ul>${m.lista.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : '')
    + (m.perClaude ? '<div class="t"><span>Lo legge Claude</span></div>' : '')
    + (m.proposta && !m.esito ? '<div class="r"><button type="button" class="pieno" data-a="Tenuta">Tieni</button><button type="button" data-a="Annullata">Annulla</button><button type="button" data-a="Passata a Claude">Lascia a Claude</button></div>' : '')
    + (m.esito ? `<div class="t"><span>${esc(m.esito)}</span></div>` : '') + '</div>').join('')
    : '<div class="m regole"><div>Scrivimi cosa cambiare, anche con una puntina o una freccia sul modello. Le correzioni che conosco le applico subito come proposta; le altre le passo a Claude.</div></div>'
  box.scrollTop = box.scrollHeight
}

$('#msg').addEventListener('click', async (e) => {
  const t = e.target as HTMLElement, mel = t.closest<HTMLElement>('.m'); if (!mel?.dataset.id) return
  const m = S.chat.find((x) => x.id === mel.dataset.id); if (!m) return
  const b = t.closest<HTMLButtonElement>('button[data-a]')
  if (b) {
    const r = await azione<Messaggio>('scultura.esito', { codice: S.codice, id: m.id, esito: b.dataset.a })
    if (r) await ricarica(b.dataset.a === 'Annullata' ? -1 : undefined)
    return
  }
  const p = m.punto ?? m.freccia?.[0]; if (p) { ctr.target.copy(aT(...p)); ctr.update() }
})

$('#testo').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $<HTMLFormElement>('#scrivi').requestSubmit() } })
$('#scrivi').addEventListener('submit', async (e) => {
  e.preventDefault()
  const ta = $<HTMLTextAreaElement>('#testo'), t = ta.value.trim(); if (!t && !S.allegato) return
  const a = S.allegato ?? { masse: [] }, fam = (a.freccia ? imp.freccia : imp.punto).famiglia
  if (!S.codice) {
    // senza scultura la nota va al tavolo (modelli importati) e la legge Claude
    const r = await azione<Messaggio[]>('tavolo.scrivi', { tavolo: TAVOLO, testo: t, ...a }); if (!r) return
    ta.value = ''; S.allegato = null; S.chat = r; mostraAllegato(); disegnaChat(); disegnaSegni(); setTimeout(() => void aggiornaAvvisi(), 1500); return
  }
  if (!await salvaSeServe()) return // le regole lavorano sull'ultima versione salvata
  const r = await azione<{ versione?: number }>('scultura.scrivi', { codice: S.codice, base: S.versioni[S.att].n, testo: t, versione: S.versioni[S.att].n, ...a, famiglia: fam })
  if (!r) return
  ta.value = ''; S.allegato = null; mostraAllegato()
  await ricarica(r.versione)
})

// ---------- puntine e frecce sul modello
const segni = gruppo()
function etichetta (n: string) {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d')!
  g.fillStyle = '#6fa8dc'; g.beginPath(); g.arc(32, 32, 28, 0, 7); g.fill(); g.fillStyle = '#0b1520'; g.font = 'bold 34px system-ui'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(n, 32, 34)
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), depthTest: false })); s.scale.setScalar(0.028); s.renderOrder = 9; return s
}
export function disegnaSegni (provvisoria?: { a: Messaggio['punto']; b?: Messaggio['punto'] }) {
  segni.clear()
  const tutti: Pick<Messaggio, 'punto' | 'freccia' | 'pin'>[] = S.chat.filter((m) => m.punto || m.freccia)
  if (S.allegato?.punto || S.allegato?.freccia) tutti.push({ punto: S.allegato.punto, freccia: S.allegato.freccia })
  if (provvisoria?.a && provvisoria.b) tutti.push({ freccia: [provvisoria.a, provvisoria.b] })
  for (const m of tutti) {
    const a = aT(...(m.punto ?? m.freccia![0])), s = etichetta(m.pin ? String(m.pin) : '•'); s.position.copy(a); segni.add(s)
    if (m.freccia) {
      const d = aT(...m.freccia[1]).sub(a), l = d.length()
      if (l > 0.005) { const ar = new THREE.ArrowHelper(d.normalize(), a, l, 0x6fa8dc, Math.min(0.03, l * 0.3), 0.016); ar.traverse((x) => { const mm = (x as THREE.Mesh).material as THREE.Material | undefined; if (mm) { mm.depthTest = false; x.renderOrder = 8 } }); segni.add(ar) }
    }
  }
}
