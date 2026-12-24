// LA PAGINA DI UNA SCHEDA: il tavolo coi suoi elementi, il cartellino (cosa guardare e la domanda), la libreria a
// sinistra e la riproduzione in basso. Solo vista: i file non cambiano mai.
import * as THREE from 'three'
import { avvisa, azione, chiama, esc, TAVOLO } from './chiamate.ts'
import * as EL from './elementi.ts'
import type { Effetto, Elemento, Tavolo } from './forme.ts'
import type { Particelle } from '../laboratorio/particelle.ts'
import * as LIB from './libreria.ts'
import { muoviConWasd } from '../../../comune/src/pagina/wasd.ts'
import { barraZoom } from '../../../comune/src/pagina/zoom.ts'
import { aOgniFotogramma, ctr, inquadra as inquadraVista, rend, scena, cam, main, scatola, tavolo } from './vista.ts'

const $ = <T extends HTMLElement = HTMLElement>(s: string) => document.querySelector<T>(s)!
const lista = $('#elementi'), barra = $<HTMLInputElement>('#barra'), tempoOut = $('#tempo'), bSuona = $('#bSuona')
const velSel = $<HTMLSelectElement>('#velocita'), clipTutti = $<HTMLSelectElement>('#clipTutti')
let tav: Tavolo | null = null
let primaVolta = true
let trascino = false

/** Inquadra da una vista; di lato la fila va in profondità, sennò da sinistra a destra. */
function inquadra (vista?: string) {
  const asse = vista === 'lato' || vista === 'lato-destro' ? 'z' : vista && vista !== 'com-è' ? 'x' : EL.fila.asse
  if (asse !== EL.fila.asse) { EL.fila.asse = asse; EL.disponi() }
  inquadraVista(vista)
}

// ---------- il tavolo
async function rileggi () {
  const t = await azione<Tavolo>('tavolo.leggi', { tavolo: TAVOLO }); if (!t) return
  tav = t
  document.title = `Banco dei movimenti · ${t.nome ?? t.codice}`
  $('#nomeTavolo').textContent = t.nome ? `${t.nome} (${t.codice})` : t.codice
  if (t.velocita) { EL.orologio.velocita = t.velocita; velSel.value = String(t.velocita) }
  cartellino(t)
  // via quelli tolti, dentro quelli nuovi; quelli che restano tengono il loro stato
  for (const c of [...EL.vivi.keys()]) if (!t.elementi.some((e) => e.codice === c)) EL.togli(c)
  await Promise.all(t.elementi.filter((e) => !EL.vivi.has(e.codice)).map(carica))
  for (const e of t.elementi) { const v = EL.vivi.get(e.codice); if (v) { const clipPrima = v.e.clip; v.e = e; if (e.clip !== clipPrima) EL.suona(v, e.clip ?? '') } }
  EL.disponi(t.elementi.map((e) => e.codice)); disegnaLista(); disegnaClipTutti(); disegnaMomenti()
  $('#vuoto').hidden = t.elementi.length > 0
  if (primaVolta && t.elementi.length) { primaVolta = false; inquadra('tre-quarti') }
}

async function carica (e: Elemento) {
  const r = await chiama(() => window.movimenti.azione<{ tipo: string; byte?: Uint8Array; effetto?: Effetto | Particelle }>('tavolo.file', { tavolo: TAVOLO, elemento: e.codice }))
  const vuoto = (errore: string): EL.Vivo => ({ e, gruppo: new THREE.Group(), clip: [], morph: [], nomiMorph: [], pesoFisso: 1, respira: true, info: '', errore, momenti: [] })
  if (!r) { EL.metti(vuoto('Il file non si legge (vedi l\'avviso)')); return }
  try {
    EL.metti(r.effetto ? EL.caricaEffetto(e, r.effetto) : await EL.caricaModello(e, r.byte!))
  } catch (x) { EL.metti(vuoto(`Non si apre: ${(x as Error).message}`)) }
}

function cartellino (t: Tavolo) {
  const k = t.cartellino, chiuso = sessionStorage.getItem(`cartellino.${TAVOLO}`) === 'chiuso'
  $('#cartellino').hidden = !k || chiuso; $('#cartellinoApri').hidden = !k || !chiuso
  if (!k) return
  $('#guarda').textContent = k.guarda ?? ''; $('#guarda').parentElement!.hidden = !k.guarda
  $('#domanda').textContent = k.domanda ?? ''; $('#domandaBox').hidden = !k.domanda
  $('#cartellino').classList.toggle('solo', !k.guarda || !k.domanda)
}
$('#cartellinoChiudi').addEventListener('click', () => { sessionStorage.setItem(`cartellino.${TAVOLO}`, 'chiuso'); if (tav) cartellino(tav) })
$('#cartellinoApri').addEventListener('click', () => { sessionStorage.removeItem(`cartellino.${TAVOLO}`); if (tav) cartellino(tav) })

// ---------- la colonna degli elementi
function disegnaLista () {
  if (!tav) return
  lista.innerHTML = tav.elementi.map((e) => {
    const v = EL.vivi.get(e.codice)
    const clip = v?.clip.length ? `<label>Animazione <select data-clip><option value="">riposo</option>${v.clip.map((c) => `<option ${c.name === (e.clip || (v.sempreScheletro ? v.clip[0]?.name : '')) ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</select></label>` : ''
    const esp = v?.nomiMorph.length ? `<label>Espressione <select data-esp><option value="">nessuna</option>${v.nomiMorph.map((n) => `<option ${n === e.espressione ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select></label>
      <label ${e.espressione ? '' : 'hidden'} title="«Respira»: sale e scende ogni 2 secondi col tempo del tavolo; tolto, resta al peso del cursore"><input type="checkbox" data-respira ${v.respira ? 'checked' : ''}> respira <input type="range" min="0" max="1" step="0.01" value="${v.pesoFisso}" data-peso ${v.respira ? 'disabled' : ''}></label>` : ''
    const par = v?.effetto ? Object.entries(v.effetto.effetto.parametri).map(([k, p]) => `<label title="${esc(k)}">${esc(p.nome ?? k)} <input type="range" min="${p.min}" max="${p.max}" step="${(p.max - p.min) / 100}" value="${v.effetto!.materiale.uniforms[k].value}" data-par="${esc(k)}"></label>`).join('') : ''
    return `<li data-c="${e.codice}" class="${e.visibile ? '' : 'spento'}">
      <div class="testa"><input type="checkbox" data-vis ${e.visibile ? 'checked' : ''} title="Mostra o nascondi"><span class="nome" title="${esc(e.file)}">${esc(e.nome)}</span><button type="button" data-togli title="Togli dal tavolo (il file resta dov'è)">✕</button></div>
      <div class="tipo">${v?.particelle ? 'particelle' : e.tipo === 'effetto' ? 'effetto grafico' : e.file.toLowerCase().endsWith('.bvh') ? 'mocap' : 'modello'} · ${esc(e.codice)}</div>
      ${e.nota ? `<p class="nota">${esc(e.nota)}</p>` : ''}
      ${v?.errore ? `<div class="errore">${esc(v.errore)}</div>` : ''}
      ${clip}${esp}${par}
      ${v?.info ? `<div class="info">${esc(v.info)}</div>` : ''}
      ${(v?.effetto?.effetto.descrizione ?? v?.particelle?.p.descrizione) ? `<div class="info">${esc(v?.effetto?.effetto.descrizione ?? v?.particelle?.p.descrizione ?? '')}</div>` : ''}
    </li>`
  }).join('')
}
const elDi = (n: HTMLElement) => n.closest<HTMLElement>('li')?.dataset.c ?? ''
lista.addEventListener('change', async (ev) => {
  const n = ev.target as HTMLInputElement, c = elDi(n), v = EL.vivi.get(c); if (!v) return
  if (n.matches('[data-vis]')) { await azione('tavolo.cambia', { tavolo: TAVOLO, elemento: c, visibile: n.checked }); await rileggi() }
  else if (n.matches('[data-clip]')) { await azione('tavolo.cambia', { tavolo: TAVOLO, elemento: c, clip: n.value }); await rileggi() }
  else if (n.matches('[data-esp]')) { if (!n.value) EL.esprimi(v, undefined, 0); await azione('tavolo.cambia', { tavolo: TAVOLO, elemento: c, espressione: n.value }); await rileggi() }
  else if (n.matches('[data-respira]')) { v.respira = n.checked; disegnaLista() }
})
lista.addEventListener('input', (ev) => {
  const n = ev.target as HTMLInputElement, v = EL.vivi.get(elDi(n)); if (!v) return
  if (n.matches('[data-peso]')) v.pesoFisso = Number(n.value)
  else if (n.matches('[data-par]') && v.effetto) v.effetto.materiale.uniforms[n.dataset.par!].value = Number(n.value)
})
lista.addEventListener('click', async (ev) => {
  const b = (ev.target as HTMLElement).closest('[data-togli]'); if (!b) return
  await azione('tavolo.togli', { tavolo: TAVOLO, elemento: elDi(b as HTMLElement) }); await rileggi()
})

// ---------- la stessa animazione per tutti
function disegnaClipTutti () {
  const nomi = [...new Set([...EL.vivi.values()].flatMap((v) => v.clip.map((c) => c.name)))]
  clipTutti.innerHTML = `<option value="">—</option><option value="·riposo">riposo</option>${nomi.map((n) => `<option>${esc(n)}</option>`).join('')}`
  clipTutti.parentElement!.hidden = nomi.length === 0
}
clipTutti.addEventListener('change', async () => {
  const n = clipTutti.value === '·riposo' ? '' : clipTutti.value; if (!clipTutti.value) return
  for (const v of EL.vivi.values()) if (v.clip.length && (!n || v.clip.some((c) => c.name === n))) await azione('tavolo.cambia', { tavolo: TAVOLO, elemento: v.e.codice, clip: n })
  EL.orologio.tempo = 0; clipTutti.value = ''; await rileggi()
})

// ---------- la riproduzione
const fmt = (s: number) => s.toFixed(2).replace('.', ',') + ' s'
function suona (si: boolean) { EL.orologio.pausa = !si; bSuona.textContent = si ? '⏸' : '▶' }
bSuona.addEventListener('click', () => suona(EL.orologio.pausa))
$('#bInizio').addEventListener('click', () => EL.daCapo())
$('#bIndietro').addEventListener('click', () => { suona(false); EL.orologio.tempo = Math.max(0, EL.orologio.tempo - 1 / 30) })
$('#bAvanti').addEventListener('click', () => { suona(false); EL.orologio.tempo += 1 / 30 })
velSel.addEventListener('change', async () => { EL.orologio.velocita = Number(velSel.value); await azione('tavolo.velocita', { tavolo: TAVOLO, velocita: EL.orologio.velocita }) })
barra.addEventListener('input', () => { trascino = true; const d = EL.durata(); EL.orologio.tempo = Math.floor(EL.orologio.tempo / d) * d + Number(barra.value) * d })
barra.addEventListener('change', () => { trascino = false })
aOgniFotogramma((dt) => {
  EL.passo(dt)
  const d = EL.durata(), t = EL.orologio.tempo % d
  if (!trascino) barra.value = String(t / d)
  tempoOut.textContent = `${fmt(t)} / ${fmt(d)}`
})
addEventListener('keydown', (ev) => {
  if ((ev.target as HTMLElement).closest('input, select, textarea')) return
  if (ev.key === ' ') { ev.preventDefault(); suona(EL.orologio.pausa) } else if (ev.key === 'ArrowLeft') $('#bIndietro').click()
  else if (ev.key === 'ArrowRight') $('#bAvanti').click()
  else if (ev.key === 'Home') $('#bInizio').click()
  else if (ev.key === ']') saltaMomento(1)
  else if (ev.key === '[') saltaMomento(-1)
  else if (ev.key.toLowerCase() === 'p' && !ev.ctrlKey) bScheletro.click()   // P = punti (S ora è WASD)
})

// ---------- i momenti chiave sulla barra del tempo e i punti dello scheletro
const segni = $('#momenti'), bScheletro = $('#bScheletro')
const COLORE_MOMENTO = { appoggio: '#3f9d6a', stacco: '#e08a3c', estremo: '#b9a4f0' } as const
let momenti: ReturnType<typeof EL.momentiSulGiro> = []
function disegnaMomenti () {
  momenti = EL.momentiSulGiro()
  const d = EL.durata(), piu = new Set(momenti.map((x) => x.modello)).size > 1
  // stile dato dal codice (la pagina non ammette stili scritti dentro l'HTML)
  segni.replaceChildren(...momenti.map((x, i) => {
    const b = document.createElement('button')
    b.type = 'button'; b.className = `segno ${x.m.genere}`; b.dataset.i = String(i)
    b.style.left = `${(x.t / d * 100).toFixed(3)}%`; b.style.background = COLORE_MOMENTO[x.m.genere]
    b.title = `${fmt(x.t)} · ${x.m.nome}${piu ? ' · ' + x.modello : ''}\nClic: vai qui (tasti [ e ] per il momento prima e dopo)`
    return b
  }))
  $('#legendaMomenti').hidden = momenti.length === 0
}
segni.addEventListener('click', (ev) => {
  const b = (ev.target as HTMLElement).closest<HTMLElement>('.segno'); if (!b) return
  const x = momenti[Number(b.dataset.i)]; if (!x) return
  suona(false); const d = EL.durata(); EL.orologio.tempo = Math.floor(EL.orologio.tempo / d) * d + x.t
})
function saltaMomento (verso: 1 | -1) {
  if (!momenti.length) return
  suona(false)
  const d = EL.durata(), giro = Math.floor(EL.orologio.tempo / d) * d, t = EL.orologio.tempo - giro
  const x = verso > 0 ? momenti.find((m) => m.t > t + 1e-3) : [...momenti].reverse().find((m) => m.t < t - 1e-3)
  EL.orologio.tempo = x ? giro + x.t : verso > 0 ? giro + d + momenti[0].t : Math.max(0, giro - d + momenti[momenti.length - 1].t)
}
function accendiScheletro (si: boolean) { EL.scheletro(si); bScheletro.classList.toggle('acceso', si); bScheletro.setAttribute('aria-pressed', String(si)) }
bScheletro.addEventListener('click', () => accendiScheletro(!EL.vedi.scheletro))
accendiScheletro(EL.vedi.scheletro)

// ---------- viste, file, scheda nuova
for (const b of document.querySelectorAll<HTMLButtonElement>('[data-vista]')) b.addEventListener('click', () => inquadra(b.dataset.vista))
$('#bMetti').addEventListener('click', async () => { const r = await chiama(() => window.movimenti.scegliFile(TAVOLO)); if (r?.length) await rileggi() })
$('#bScheda').addEventListener('click', () => void chiama(() => window.movimenti.nuovaScheda()))
rend.debug.onShaderError = (_gl, _p, _v, f) => { avvisa(`Un effetto ha lo shader rotto: ${(_gl.getShaderInfoLog(f) ?? '').slice(0, 300)}`) }

// la porta di Claude: dopo un cambio si rilegge; per la foto si gira la vista (e si ferma il tempo dove chiesto)
window.movimenti.suEvento(async (x) => {
  if (x.tipo === 'aggiorna' && (!x.tavolo || x.tavolo === TAVOLO)) await rileggi()
  if (x.tipo === 'vista') { if (typeof x.tempo === 'number') { suona(false); EL.orologio.tempo = x.tempo }; inquadra(x.vista) }
  // la foto della porta: la vista 3D disegnata qui e mandata come PNG, anche se la finestra è coperta (pc2 21/12:
  // la foto della finestra intera falliva quando un'altra finestra la copriva)
  if (x.tipo === 'foto' && x.richiesta) {
    if (typeof x.tempo === 'number') { suona(false); EL.orologio.tempo = x.tempo }
    // finestra ridotta a icona = tela minuscola (pc2 21/12: foto 300×150 senza errori): si disegna a 1280×800 e poi si torna com'era
    const tela = rend.domElement, prima = { w: tela.width, h: tela.height, pr: rend.getPixelRatio(), asp: cam.aspect }
    const piccola = tela.width < 640 || tela.height < 400
    if (piccola) { rend.setPixelRatio(1); rend.setSize(1280, 800, false); cam.aspect = 1280 / 800; cam.updateProjectionMatrix() }
    inquadra(x.vista); EL.passo(0); rend.render(scena, cam)
    const png = tela.toDataURL('image/png')
    if (piccola) { rend.setPixelRatio(prima.pr); rend.setSize(prima.w / prima.pr, prima.h / prima.pr, false); cam.aspect = prima.asp; cam.updateProjectionMatrix() }
    window.movimenti.foto(x.richiesta, png)
  }
})

void LIB.carica(() => void rileggi())
void rileggi()

// spostarsi con WASD (base comune, Nico 22/12): W/S avanti e indietro, A/D di lato, Q/E giù e su, Maiusc più veloce
muoviConWasd({ chiave: 'movimenti', camera: cam.position, guardato: ctr.target, aggiorna: () => ctr.update() })
// zoom a barra sul lato destro della vista, insieme alla rotella (base comune, Nico 24/12)
barraZoom({ contenitore: main, chiave: 'movimenti', camera: cam.position, guardato: ctr.target, aggiorna: () => ctr.update(),
  grandezza: () => { const b = scatola(tavolo, true); if (b.isEmpty()) return 1.8; const s = b.getSize(new THREE.Vector3()); return Math.max(s.x, s.y, s.z) }, ascolta: aOgniFotogramma, rotella: rend.domElement })
ctr.enableZoom = false   // la rotella la fa la barra, a passo fisso
