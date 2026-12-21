// IL TAVOLO NELLA PAGINA: i modelli da guardare accanto alla scultura (modelli studio e importati), in fila a destra
// di lei, coi piedi a terra. Si accendono, si spengono, si mostrano in creta o coi loro colori, si spostano nella fila.
// I file li legge il programma (tavolo.file); qui si trasformano solo in oggetti della scena.
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { OBJLoader } from 'three/examples/jsm/loaders/OBJLoader.js'
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js'
import type { CartellaStudio, FileModello, ModelloTavolo, Tavolo } from '../laboratorio/tavolo.ts'
import { azione, chiama } from './chiamate.ts'
import { $, avvisa, esc } from './stato.ts'
import { busto, cam, ctr, scena } from './vista.ts'

/** Il tavolo di questa finestra: arriva nell'indirizzo della pagina (ogni finestra il suo). */
export const TAVOLO = new URLSearchParams(location.search).get('tavolo') ?? 'TAV-0001'
const DISTANZA = 0.18                         // spazio fra un modello e l'altro (m)
const fila = new THREE.Group(); fila.name = 'tavolo'; scena.add(fila)
const caricati = new Map<string, { gruppo: THREE.Group; altezza: number; scala: number }>()
const cretaPiena = new THREE.MeshStandardMaterial({ color: '#c9b49a', roughness: 0.82, metalness: 0 })
let tavolo: Tavolo = { codice: TAVOLO, modelli: [] }
const chiaveVisibile = `scultura.visibile.${TAVOLO}`
let scultaVisibile = localStorage.getItem(chiaveVisibile) !== 'no'   // la scultura si può spegnere per guardare solo i modelli

/** I file di un modello diventano un gruppo three (glb e gltf incorporato, obj, stl). */
async function costruisci (ff: FileModello[]): Promise<THREE.Group> {
  const g = new THREE.Group()
  for (const f of ff) {
    const est = f.nome.toLowerCase().split('.').pop(), buf = f.byte.buffer.slice(f.byte.byteOffset, f.byte.byteOffset + f.byte.byteLength) as ArrayBuffer
    if (est === 'glb' || est === 'gltf') {
      const r = await new GLTFLoader().parseAsync(est === 'gltf' ? new TextDecoder().decode(buf) : buf, '')
      g.add(r.scene)
    } else if (est === 'obj') g.add(new OBJLoader().parse(new TextDecoder().decode(buf)))
    else if (est === 'stl') {
      const geo = new STLLoader().parse(buf); geo.rotateX(-Math.PI / 2)     // gli stl hanno z in alto, three y
      if (!geo.attributes.normal) geo.computeVertexNormals()
      g.add(new THREE.Mesh(geo, cretaPiena))
    }
  }
  g.traverse((o) => { if ((o as THREE.Mesh).isMesh) { const m = o as THREE.Mesh; m.userData.originale = m.material } })
  return g
}

/** Le misure di un modello caricato: altezza vera; se è in centimetri o millimetri si porta in metri. */
function normalizza (g: THREE.Group) {
  const b = new THREE.Box3().setFromObject(g), h = b.max.y - b.min.y
  const scala = h > 1000 ? 0.001 : h > 20 ? 0.01 : 1
  g.scale.setScalar(scala)
  return { altezza: h * scala, scala }
}

function vesti (m: ModelloTavolo) {
  const c = caricati.get(m.codice); if (!c) return
  c.gruppo.visible = m.visibile
  c.gruppo.traverse((o) => { if ((o as THREE.Mesh).isMesh) { const x = o as THREE.Mesh; x.material = m.creta ? cretaPiena : x.userData.originale } })
}

/** Mette in fila i modelli visibili a destra della scultura, coi piedi a terra e centrati in profondità. */
function inFila () {
  busto.visible = scultaVisibile
  const bb = new THREE.Box3()
  if (scultaVisibile && busto.geometry.attributes.position) bb.setFromObject(busto)
  let x = bb.isEmpty() ? 0 : bb.max.x + DISTANZA
  for (const m of tavolo.modelli) {
    const c = caricati.get(m.codice); if (!c || !m.visibile) continue
    c.gruppo.position.set(0, 0, 0); c.gruppo.updateMatrixWorld(true)
    const b = new THREE.Box3().setFromObject(c.gruppo)
    c.gruppo.position.set(x - b.min.x, -b.min.y, -(b.min.z + b.max.z) / 2)
    x += b.max.x - b.min.x + DISTANZA
  }
}

/** Inquadra tutto ciò che si vede sul tavolo (tasto F). */
const DIREZIONI: Record<string, [number, number, number]> = { fronte: [0, 0.08, 1], retro: [0, 0.08, -1], lato: [1, 0.08, 0], 'lato-destro': [-1, 0.08, 0], 'tre-quarti': [0.62, 0.12, 0.78], alto: [0, 1, 0.35] }
export function inquadraTutto (vista = 'fronte') {
  inFila()
  const b = new THREE.Box3()
  if (busto.visible && busto.geometry.attributes.position) b.expandByObject(busto)
  for (const m of tavolo.modelli) { const c = caricati.get(m.codice); if (c && m.visibile) b.expandByObject(c.gruppo) }
  if (b.isEmpty()) return
  const centro = b.getCenter(new THREE.Vector3()), dim = b.getSize(new THREE.Vector3())
  // la cassetta degli strumenti copre la sinistra della vista: si inquadra nella parte libera, a destra di lei
  const v = $('#vista').getBoundingClientRect(), a = $('#attrezzi').getBoundingClientRect()
  const coperto = v.width ? Math.min(0.45, Math.max(0, (a.right - v.left + 12) / v.width)) : 0
  const tan = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2))
  const d = Math.max(dim.y, dim.x / (cam.aspect * (1 - coperto))) / 2 / tan * 1.12 + dim.z / 2
  const largo = 2 * d * tan * cam.aspect
  if (vista === 'fronte' || vista === 'retro') centro.x -= (vista === 'fronte' ? 1 : -1) * coperto / 2 * largo
  const dir = new THREE.Vector3(...(DIREZIONI[vista] ?? DIREZIONI.fronte)).normalize()
  ctr.target.copy(centro); cam.position.copy(centro).addScaledVector(dir, d); ctr.update()
}

async function carica (m: ModelloTavolo) {
  if (caricati.has(m.codice)) return
  const ff = await azione<FileModello[]>('tavolo.file', { tavolo: TAVOLO, codice: m.codice }); if (!ff) return
  try {
    const g = await costruisci(ff), { altezza, scala } = normalizza(g)
    g.name = m.codice; fila.add(g); caricati.set(m.codice, { gruppo: g, altezza, scala })
  } catch (e) { avvisa(`«${m.nome}» non si apre: ${(e as Error).message}`, true) }
}

/** Rilegge il tavolo dal programma, carica i modelli nuovi, toglie quelli tolti e ridisegna la fila. */
export async function aggiorna (inquadra = false) {
  const t = await azione<Tavolo>('tavolo.leggi', { tavolo: TAVOLO }); if (!t) return
  tavolo = t
  for (const [c, x] of caricati) if (!t.modelli.some((m) => m.codice === c)) { fila.remove(x.gruppo); caricati.delete(c) }
  elenca()
  for (const m of t.modelli) { await carica(m); vesti(m) }
  elenca(); inFila(); void elencaTavoli(); if (inquadra) inquadraTutto()
}
/** La scultura aperta in questa finestra: il tavolo la ricorda per la prossima volta. */
export const sculturaDelTavolo = () => tavolo.scultura
export const ricordaScultura = (codice: string) => { void azione('tavolo.scultura', { tavolo: TAVOLO, codice }) }
/** Dopo che la superficie della scultura cambia, la fila si riallinea (la scultura può allargarsi). */
export const dopoScultura = () => inFila()

const cm = (m: number) => Math.round(m * 100) + ' cm'
function elenca () {
  $('#tavolo').innerHTML = `<li class="scultura"><label><input type="checkbox" data-scultura ${scultaVisibile ? 'checked' : ''}> La scultura</label></li>` +
    tavolo.modelli.map((m, i) => {
      const c = caricati.get(m.codice)
      return `<li data-c="${esc(m.codice)}"><label title="${esc(m.file.join('\n'))}"><input type="checkbox" data-v ${m.visibile ? 'checked' : ''}> ${esc(m.nome)}</label>
        <small>${c ? cm(c.altezza) + (c.scala !== 1 ? ' · era in ' + (c.scala === 0.01 ? 'cm' : 'mm') : '') : 'si apre…'} · ${m.file.length > 1 ? m.file.length + ' file' : '1 file'}</small>
        <span class="r"><button type="button" data-a="creta" aria-pressed="${!!m.creta}" title="Mostralo color creta, come la scultura">Creta</button><button type="button" data-a="su" ${i ? '' : 'disabled'} title="Più vicino alla scultura">◀</button><button type="button" data-a="giu" ${i < tavolo.modelli.length - 1 ? '' : 'disabled'} title="Più lontano">▶</button><button type="button" data-a="togli" title="Toglilo dal tavolo (il file resta dov'è)">✕</button></span></li>`
    }).join('')
}

$('#tavolo').addEventListener('change', (e) => {
  const el = e.target as HTMLInputElement
  if (el.dataset.scultura != null) { scultaVisibile = el.checked; localStorage.setItem(chiaveVisibile, el.checked ? 'si' : 'no'); inFila(); return }
  const c = el.closest<HTMLElement>('li[data-c]')?.dataset.c; if (!c) return
  void azione('tavolo.cambia', { tavolo: TAVOLO, codice: c, visibile: el.checked }).then(() => aggiorna())
})
$('#tavolo').addEventListener('click', (e) => {
  const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-a]'); if (!b) return
  const c = b.closest<HTMLElement>('li[data-c]')!.dataset.c!, m = tavolo.modelli.find((x) => x.codice === c)!
  const fatto = () => aggiorna()
  if (b.dataset.a === 'creta') void azione('tavolo.cambia', { tavolo: TAVOLO, codice: c, creta: !m.creta }).then(fatto)
  else if (b.dataset.a === 'su' || b.dataset.a === 'giu') void azione('tavolo.sposta', { tavolo: TAVOLO, codice: c, verso: b.dataset.a === 'su' ? -1 : 1 }).then(fatto)
  else if (b.dataset.a === 'togli') void azione('tavolo.togli', { tavolo: TAVOLO, codice: c }).then(fatto)
})
$('#bImporta').addEventListener('click', async () => { const m = await chiama(() => window.scultura.importa(TAVOLO)); if (m) await aggiorna(true) })
$('#bFinestra').addEventListener('click', () => void chiama(() => window.scultura.nuovaFinestra()))

// ---------- modelli studio: cartelle ricordate dal banco, da sfogliare e mettere sul tavolo con un clic
async function sfoglia () {
  const cc = await azione<CartellaStudio[]>('studio.sfoglia'); if (!cc) return
  $('#studio').innerHTML = cc.length ? cc.map((c) => `<details open><summary>${esc(c.nome)} <button type="button" class="piccolo" data-togli="${esc(c.cartella)}" title="Non mostrare più questa cartella (i file restano)">✕</button></summary>
    ${c.gruppi.length ? c.gruppi.map((g) => `<div class="gruppo"><button type="button" class="nome" data-file="${esc(JSON.stringify(g.file))}" data-nome="${esc(g.nome.split(/[\\/]/).pop())}" title="Metti sul tavolo tutti i file della cartella come un modello solo">${esc(g.nome)}${g.file.length > 1 ? ` <small>· ${g.file.length} file</small>` : ''}</button>
      ${g.file.length > 1 ? `<details class="file"><summary>un file solo</summary>${g.file.map((f) => `<button type="button" class="piccolo" data-file="${esc(JSON.stringify([f]))}" title="Solo questo file">${esc(f.split(/[\\/]/).pop())}</button>`).join('')}</details>` : ''}</div>`).join('') : '<small class="tenue">Nessun modello qui dentro</small>'}
  </details>`).join('') : '<small class="tenue">Nessuna cartella di modelli studio: aggiungine una.</small>'
}
$('#studio').addEventListener('click', async (e) => {
  const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button'); if (!b) return
  if (b.dataset.togli) { e.preventDefault(); await azione('studio.togli', { cartella: b.dataset.togli }); void sfoglia(); return }
  if (b.dataset.file) {
    const m = await azione<ModelloTavolo>('tavolo.metti', { tavolo: TAVOLO, file: JSON.parse(b.dataset.file), nome: b.dataset.nome })
    if (m) { avvisa(`«${m.nome}» è sul tavolo`); await aggiorna(true) }
  }
})
$('#bStudio').addEventListener('click', async () => { const r = await chiama(() => window.scultura.cartellaStudio()); if (r) void sfoglia() })
$('#bAggiornaStudio').addEventListener('click', () => void sfoglia())

// ---------- gli altri tavoli: si riaprono dalla tendina (ogni tavolo nella sua finestra)
async function elencaTavoli () {
  const tt = await azione<{ codice: string; modelli: string[] }[]>('tavolo.riassunto'); if (!tt) return
  $('#tavoli').innerHTML = tt.map((t) => `<option value="${esc(t.codice)}" ${t.codice === TAVOLO ? 'selected' : ''}>${esc(t.codice)}${t.modelli.length ? ' · ' + esc(t.modelli.slice(0, 3).join(', ')) + (t.modelli.length > 3 ? '…' : '') : ' · vuoto'}</option>`).join('')
}
$('#tavoli').addEventListener('focus', () => void elencaTavoli())
$('#tavoli').addEventListener('change', (e) => {
  const t = (e.target as HTMLSelectElement).value; (e.target as HTMLSelectElement).value = TAVOLO
  if (t !== TAVOLO) void chiama(() => window.scultura.apriTavolo(t))
})

/** All'apertura della finestra: tavolo, altri tavoli e modelli studio. */
export async function avviaTavolo () { await elencaTavoli(); await sfoglia(); await aggiorna(true) }
