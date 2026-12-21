// LA CRONOLOGIA DELLE AZIONI (Nico 21/12: «mi perdo con gli annulla»): le ultime azioni in un elenco sotto gli attrezzi.
// Clic su una voce = si torna a subito dopo quell'azione (annullando o ripetendo quanto serve); «✕» su un gesto fatto
// sui modelli = si toglie solo quello, tenendo i successivi (se toccano gli stessi punti avvisa prima). Quante voci si
// vedono è un'impostazione. Due livelli (Nico 21/12): in cima una linguetta per strumento con quante azioni ha; scelto uno
// strumento si vedono tutte le sue azioni, da togliere una per una. Sui pulsanti degli attrezzi un numerino dice dove
// stanno le ultime azioni (e un puntino sull'ultima). Quante voci si
// vedono è un'impostazione (localStorage scultura.cronologia, di partenza 10). Qui solo il disegno e l'ordine delle
// voci: annullare e ripetere li fanno pagina.ts, maglia.ts e bozza.ts.
import { $, esc } from './stato.ts'

export interface Voce { tipo: 'modello' | 'scultura'; attrezzo: string; nome: string; quando: number; gesto?: number }
const fatti: Voce[] = [], disfatti: Voce[] = []
const MASSIMO = 60
export const quanteVoci = () => Math.max(3, Math.min(30, Number(localStorage.getItem('scultura.cronologia')) || 10))

interface Azioni { annulla (): boolean; ripeti (): boolean; togli (gesto: number, forza: boolean): number | true }
let az: Azioni = { annulla: () => false, ripeti: () => false, togli: () => true }
export function collegaCronologia (a: Azioni) { az = a }

/** Un'azione nuova: entra in cima e le azioni annullate non si possono più ripetere. */
export function nuovaAzione (tipo: Voce['tipo'], attrezzo: string, nome: string, gesto?: number) {
  fatti.push({ tipo, attrezzo, nome, quando: Date.now(), gesto }); if (fatti.length > MASSIMO) fatti.shift()
  disfatti.length = 0; disegna()
}
export const ultimaFatta = () => fatti.at(-1)
export const prossimaDaRipetere = () => disfatti.at(-1)
export function segnaAnnullata () { const v = fatti.pop(); if (v) disfatti.push(v); disegna() }
export function segnaRifatta () { const v = disfatti.pop(); if (v) fatti.push(v); disegna() }
/** Una scultura nuova o riaperta: le sue azioni di prima non valgono più. */
export function dimenticaScultura () { for (const p of [fatti, disfatti]) for (let i = p.length - 1; i >= 0; i--) if (p[i].tipo === 'scultura') p.splice(i, 1); disegna() }

let avvisata = -1    // la voce che ha già avvisato di toccare gli stessi punti delle azioni dopo
const ora = (t: number) => new Date(t).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit', second: '2-digit' })

let filtro: string | null = null   // lo strumento scelto nella cronologia (null = tutte le azioni, le ultime)
const nomeDi = (t: string) => document.querySelector(`#attrezzi button[data-t="${t}"]`)?.textContent ?? t

/** I numerini sui pulsanti degli attrezzi: quante azioni fatte con quello strumento, il puntino sull'ultima. */
function indicatori () {
  const conta = new Map<string, number>(); for (const v of fatti) conta.set(v.attrezzo, (conta.get(v.attrezzo) ?? 0) + 1)
  for (const b of document.querySelectorAll<HTMLElement>('#attrezzi button[data-t]')) {
    const n = conta.get(b.dataset.t!) ?? 0
    if (n) b.dataset.azioni = String(n); else delete b.dataset.azioni
    b.classList.toggle('ultima-azione', fatti.at(-1)?.attrezzo === b.dataset.t)
  }
}

function disegna () {
  indicatori()
  const box = $('#cronologia'), n = quanteVoci()
  const strumenti = [...new Set(fatti.map((v) => v.attrezzo))]
  if (filtro && !strumenti.includes(filtro)) filtro = null
  const linguette = strumenti.length ? `<div class="filtri"><button type="button" data-filtro="" aria-pressed="${!filtro}">Tutte</button>${strumenti.map((t) => `<button type="button" data-filtro="${esc(t)}" aria-pressed="${filtro === t}">${esc(nomeDi(t))} <b>${fatti.filter((v) => v.attrezzo === t).length}</b></button>`).join('')}</div>` : ''
  if (filtro) {
    // le azioni di uno strumento: tutte, ognuna da togliere da sola (le altre restano)
    const qui = fatti.map((v, k) => [v, k] as const).filter(([v]) => v.attrezzo === filtro)
    box.innerHTML = `<small>Azioni con ${esc(nomeDi(filtro))}</small>` + linguette + qui.map(([v, k]) => `<div class="voce" title="${esc(ora(v.quando))}${v.gesto == null ? ' · si annulla solo tornando indietro dalla vista «Tutte»' : ''}"><span>${k + 1}. ${esc(v.nome.split(' · ').slice(1).join(' · ') || v.nome)} <i>${esc(ora(v.quando))}</i></span>${bottone(v)}</div>`).join('')
    return
  }
  const vf = fatti.slice(-n), vd = [...disfatti].reverse().slice(0, Math.max(0, n - vf.length))
  box.innerHTML = '<small>Ultime azioni</small>' + linguette + (!vf.length && !vd.length ? '<p class="vuota">Ancora niente</p>' : '')
    + vf.map((v, i) => { const k = fatti.length - vf.length + i; return `<div class="voce${k === fatti.length - 1 ? ' qui' : ''}" data-f="${k}" title="${esc(ora(v.quando))} · clic: torna a subito dopo questa azione"><span>${esc(v.nome)}</span>${bottone(v)}</div>` }).join('')
    + vd.map((v, i) => `<div class="voce annullata" data-d="${i}" title="Annullata · clic: rifalla (con quelle prima)"><span>${esc(v.nome)}</span></div>`).join('')
}
const bottone = (v: Voce) => v.gesto != null ? `<button type="button" class="via${avvisata === v.gesto ? ' avviso' : ''}" data-togli="${v.gesto}" title="${avvisata === v.gesto ? 'Le azioni dopo toccano gli stessi punti: clic di nuovo per toglierla lo stesso' : 'Togli solo questa azione, le altre restano'}">✕</button>` : ''

document.addEventListener('DOMContentLoaded', disegna)
$('#cronologia').addEventListener('click', (e) => {
  const t = e.target as HTMLElement
  const f = t.closest<HTMLElement>('[data-filtro]')
  if (f) { filtro = f.dataset.filtro || null; disegna(); return }
  const via = t.closest<HTMLElement>('[data-togli]')
  if (via) {
    const g = Number(via.dataset.togli), r = az.togli(g, avvisata === g)
    if (r === true) { avvisata = -1; const i = fatti.findIndex((v) => v.gesto === g); if (i >= 0) fatti.splice(i, 1) } else avvisata = g
    disegna(); return
  }
  const v = t.closest<HTMLElement>('.voce'); if (!v || filtro) return
  if (v.dataset.f != null) { const k = Number(v.dataset.f); while (fatti.length - 1 > k && az.annulla()) { /* indietro fino a lì */ } }
  if (v.dataset.d != null) { const k = Number(v.dataset.d); for (let i = 0; i <= k && az.ripeti(); i++) { /* avanti fino a lì */ } }
})
