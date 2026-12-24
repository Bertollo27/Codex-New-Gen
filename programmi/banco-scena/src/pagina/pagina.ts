// LA PAGINA DI UNA SCHEDA: la scena 3D a tutto schermo e, sotto, i cursori del pannello del motore e «Nuovo seme».
// Solo vista: chiede al programma di cambiare la scena e mostra i pezzi man mano che il motore li manda. Mentre si
// rigenera resta la scena di prima; ogni pezzo nuovo prende il posto del suo (prima la stanza, poi i mobili).
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { chiama as chiamaComune } from '../../../comune/src/pagina/chiama.ts'
import { muoviConWasd } from '../../../comune/src/pagina/wasd.ts'
import { barraZoom } from '../../../comune/src/pagina/zoom.ts'
import type { Risposta } from '../../../comune/src/risposta.ts'
import { etichetta, type Cursore, type Pannello, type Scelta } from '../laboratorio/pannello-forma.ts'
import type { Notizia, Scena } from '../laboratorio/regia.ts'

interface PortaScena { azione<T> (nome: string, dati?: unknown): Promise<Risposta<T>>; suNotizia (f: (x: Notizia) => void): void }
declare global { interface Window { scena: PortaScena } }

const $ = <T extends HTMLElement = HTMLElement>(s: string) => document.querySelector<T>(s)!
const CHIAVE = new URLSearchParams(location.search).get('scena') ?? 'angolo'
const avv = $('#avviso'), statoEl = $('#stato')
let timerAvviso = 0
/** fisso = resta finché non si clicca o parte una generazione nuova (il motore che si ferma non deve sparire da solo). */
function avvisa (testo: string, errore = true, fisso = false) {
  avv.textContent = testo; avv.classList.toggle('buono', !errore); avv.classList.toggle('fisso', fisso); avv.classList.remove('giallo'); avv.hidden = false
  clearTimeout(timerAvviso); if (!fisso) timerAvviso = window.setTimeout(() => { avv.hidden = true }, errore ? 9000 : 2500)
}
avv.addEventListener('click', () => { avv.hidden = true })
const chiama = <T>(f: () => Promise<Risposta<T>>) => chiamaComune(f, { attesa: $('#attesa'), avvisa: (t) => avvisa(t) })
const azione = <T>(nome: string, dati?: unknown) => chiama(() => window.scena.azione<T>(nome, dati))

// ---------- la vista
const main = $('#vista')
const rend = new THREE.WebGLRenderer({ antialias: true })
rend.setPixelRatio(Math.min(devicePixelRatio, 2)); rend.outputColorSpace = THREE.SRGBColorSpace
rend.toneMapping = THREE.AgXToneMapping; rend.toneMappingExposure = 1.1
rend.shadowMap.enabled = true; rend.shadowMap.type = THREE.PCFSoftShadowMap
main.prepend(rend.domElement)
const scena3d = new THREE.Scene(); scena3d.background = new THREE.Color('#1a1c21')
const cam = new THREE.PerspectiveCamera(35, 1, 0.02, 100); cam.position.set(3, 2.2, 3)
const ctr = new OrbitControls(cam, rend.domElement); ctr.target.set(0, 0.6, 0); ctr.enableDamping = true; ctr.update()
scena3d.add(new THREE.HemisphereLight('#fff4e2', '#3a3027', 1.4))
const sole = new THREE.DirectionalLight('#ffe2bf', 2.6)   // luce calda del pomeriggio, come la finestra delle foto della libreria
sole.position.set(4, 5, 2.5); sole.castShadow = true; sole.shadow.mapSize.set(2048, 2048); sole.shadow.bias = -0.0004
Object.assign(sole.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4, near: 0.5, far: 20 }); scena3d.add(sole)
const riempi = new THREE.DirectionalLight('#b9c8e6', 0.6); riempi.position.set(-3, 2, 4); scena3d.add(riempi)
const tutto = new THREE.Group(); scena3d.add(tutto)
function dimensiona () { const r = main.getBoundingClientRect(); rend.setSize(r.width, r.height, false); cam.aspect = r.width / Math.max(1, r.height); cam.updateProjectionMatrix() }
new ResizeObserver(dimensiona).observe(main)
const ascoltatori: (() => void)[] = []
rend.setAnimationLoop(() => { ctr.update(); for (const f of ascoltatori) f(); rend.render(scena3d, cam) })
const grandezza = () => { const b = new THREE.Box3().setFromObject(tutto); if (b.isEmpty()) return 4; const s = b.getSize(new THREE.Vector3()); return Math.max(s.x, s.y, s.z) }
muoviConWasd({ chiave: 'scena', camera: cam.position, guardato: ctr.target, aggiorna: () => ctr.update() })
barraZoom({ contenitore: main, chiave: 'scena', camera: cam.position, guardato: ctr.target, aggiorna: () => ctr.update(), grandezza, ascolta: (f) => ascoltatori.push(f), rotella: rend.domElement })
ctr.enableZoom = false   // la rotella la fa la barra, a passo fisso (base comune)

/** Prima inquadratura: sui mobili (il soggetto della scena), dall'angolo aperto della stanza, di tre quarti e un po'
 *  dall'alto, con la stanza attorno (come le foto della libreria). Senza mobili: tutta la scena. */
function inquadra (soggetto: THREE.Object3D[]) {
  const b = new THREE.Box3(); for (const o of soggetto) b.expandByObject(o)
  if (b.isEmpty()) b.setFromObject(tutto); if (b.isEmpty()) return
  const c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3())
  c.y = Math.min(c.y, 0.6)
  const dir = new THREE.Vector3(1, 0.8, 1).normalize(), r = Math.max(0.9, Math.hypot(s.x, s.y, s.z) / 2) * 1.5
  cam.position.copy(c).addScaledVector(dir, r / Math.sin(THREE.MathUtils.degToRad(cam.fov / 2))); ctr.target.copy(c); ctr.update()
}

// ---------- i pezzi della scena
const caricatore = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)   // la scena allegata al programma è compressa
const pezzi = new Map<string, THREE.Object3D>()      // nome#n → oggetto
const nascosti = new Map<string, THREE.Object3D>()   // pezzi della scena di prima coperti da quelli nuovi del giro in corso
let arrivati = new Set<string>(), primaVolta = true, giro = 0
const chiavePezzo = (nome: string, n: number) => `${nome}#${n}`

async function metti (nome: string, n: number, glb: string, mioGiro: number) {
  const byte = await azione<Uint8Array>('scena.glb', { file: glb }); if (!byte || mioGiro !== giro) return
  const buf = byte.buffer.slice(byte.byteOffset, byte.byteOffset + byte.byteLength) as ArrayBuffer
  const g = await caricatore.parseAsync(buf, '')
  if (mioGiro !== giro) return
  g.scene.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = true; m.receiveShadow = true } })
  const k = chiavePezzo(nome, n), vecchio = pezzi.get(k)
  if (vecchio) {
    // si nasconde e basta: se il motore si ferma a metà torna al suo posto
    if (nascosti.has(k)) { tutto.remove(vecchio); libera(vecchio) } else { vecchio.visible = false; nascosti.set(k, vecchio) }
  }
  tutto.add(g.scene); pezzi.set(k, g.scene); arrivati.add(k)
  $('#vuoto').hidden = true
  if (primaVolta && pezzi.size === 1) inquadra([])   // la prima cosa che arriva: si guarda tutto, poi i mobili alla fine
}
/** Un pezzo della scena già pronta mostrata all'apertura: va solo dove la scena vera non ha ancora niente; la fine
 *  della vera lo toglie (non è fra gli «arrivati»). */
async function mettiAnteprima (nome: string, n: number, glb: string) {
  const byte = await azione<Uint8Array>('scena.glb', { file: glb }); if (!byte) return
  const g = await caricatore.parseAsync(byte.buffer.slice(byte.byteOffset, byte.byteOffset + byte.byteLength) as ArrayBuffer, '')
  const k = chiavePezzo(nome, n); if (pezzi.has(k)) { libera(g.scene); return }
  g.scene.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = true; m.receiveShadow = true } })
  tutto.add(g.scene); pezzi.set(k, g.scene); $('#vuoto').hidden = true
  if (!primaVolta) return
  const mobili = [...pezzi.entries()].filter(([c]) => !c.startsWith('stanza#')).map(([, o]) => o)
  inquadra(mobili.length ? mobili : [])   // inquadrata già come sarà la vera: sui mobili
}
function libera (o: THREE.Object3D) {
  o.traverse((x) => { const m = x as THREE.Mesh; if (m.isMesh) { m.geometry.dispose(); for (const t of [m.material].flat()) (t as THREE.Material).dispose() } })
}
/** Finita una generazione: via i pezzi che la scena nuova non ha (es. una sedia in meno). */
function togliVecchi () {
  for (const [k, o] of pezzi) if (!arrivati.has(k)) { tutto.remove(o); libera(o); pezzi.delete(k) }
  for (const o of nascosti.values()) { tutto.remove(o); libera(o) }
  nascosti.clear(); arrivati = new Set()
}
/** Generazione fermata a metà: via i pezzi nuovi, torna intera la scena di prima. */
function rimettiVecchi () {
  for (const [k, o] of nascosti) { const nuovo = pezzi.get(k); if (nuovo && nuovo !== o) { tutto.remove(nuovo); libera(nuovo) } o.visible = true; pezzi.set(k, o) }
  for (const k of arrivati) if (!nascosti.has(k)) { const o = pezzi.get(k); if (o) { tutto.remove(o); libera(o); pezzi.delete(k) } }
  nascosti.clear(); arrivati = new Set()
}

// ---------- cursori e seme
let sc: Scena | null = null, pannello: Pannello | null = null
const valoreDi = (c: Cursore) => c.id === 'lusso' ? sc!.ricetta.lusso : sc!.ricetta.cursori?.[c.id] ?? c.predefinito
const scritta = (c: Cursore, v: number) => { const e = etichetta(c, v); const n = c.max <= 1 ? `${Math.round(v * 100)}%` : v.toLocaleString('it-IT'); return e ? `${e} · ${n}` : n }

function disegnaCursori () {
  const box = $('#cursori'); box.replaceChildren()
  const principali = pannello!.cursori.filter((c) => !c.gruppo), altri = pannello!.cursori.filter((c) => c.gruppo)
  const uno = (c: Cursore) => {
    const el = document.createElement('label'); el.className = 'cursore'; el.title = c.descrizione ?? ''
    const t = document.createElement('span'); t.className = 'titolo'; t.textContent = c.titolo
    const r = document.createElement('input'); r.type = 'range'; r.min = String(c.min); r.max = String(c.max); r.step = String(c.passo); r.value = String(valoreDi(c)); r.dataset.id = c.id
    const o = document.createElement('output'); o.textContent = scritta(c, Number(r.value))
    r.addEventListener('input', () => { o.textContent = scritta(c, Number(r.value)) })
    r.addEventListener('change', () => void cambia(c.id === 'lusso' ? { lusso: Number(r.value) } : { cursori: { [c.id]: Number(r.value) } }))
    el.append(t, r, o); return el
  }
  // menu a scelta (composizione delle sedute, forma del piano…): «automatico» non si scrive nella ricetta
  const menu = (c: Scelta) => {
    const el = document.createElement('label'); el.className = 'cursore scelta'; el.title = c.descrizione ?? ''
    const t = document.createElement('span'); t.className = 'titolo'; t.textContent = c.titolo
    const m = document.createElement('select'); m.dataset.campo = c.campo
    for (const v of c.valori) { const o = document.createElement('option'); o.value = String(v.id); o.textContent = v.testo; m.append(o) }
    m.value = String(sc!.ricetta.scelte?.[c.campo] ?? c.predefinito)
    m.addEventListener('change', () => {
      const scelto = c.valori.find((x) => String(x.id) === m.value); if (!scelto) return
      const v = scelto.id
      void cambia({ scelte: { [c.campo]: v === c.predefinito ? null : v } })
    })
    el.append(t, m); return el
  }
  const scelte = pannello!.scelte ?? []
  for (const c of principali) box.append(uno(c))
  for (const c of scelte.filter((c) => !c.gruppo)) box.append(menu(c))
  const altreScelte = scelte.filter((c) => c.gruppo)
  if (altri.length || altreScelte.length) {
    const d = document.createElement('details'); d.className = 'altro'
    const s = document.createElement('summary'); s.textContent = 'Altro'
    const dentro = document.createElement('div'); dentro.className = 'altro-dentro'   // si apre sopra la barra, in colonna
    for (const c of altri) dentro.append(uno(c))
    for (const c of altreScelte) dentro.append(menu(c))
    d.append(s, dentro)
    box.append(d)
  }
}
function disegnaSeme () { $('#seme').textContent = sc ? `seme ${sc.ricetta.seme}` : '' }

async function cambia (d: Record<string, unknown>) {
  const s = await azione<Scena>('scena.cambia', { chiave: CHIAVE, ...d }); if (!s) return
  sc = s; disegnaSeme()
}
$('#bSeme').addEventListener('click', () => void cambia({ seme: 'nuovo' }))
addEventListener('keydown', (e) => { if (e.key.toLowerCase() === 'r' && !e.ctrlKey && !e.altKey && !(e.target instanceof HTMLInputElement)) void cambia({ seme: 'nuovo' }) })

// ---------- le notizie del motore
window.scena.suNotizia((x) => {
  if (x.chiave !== CHIAVE) return
  if (x.tipo === 'inizio') {
    rimettiVecchi(); giro++; arrivati = new Set(); $('#vuoto').textContent = 'Preparo la scena…'
    if (avv.classList.contains('fisso')) avv.hidden = true
    statoEl.classList.toggle('lavora', !x.giaFatta); fatti = []; inCostruzione = ''; inizioGiro = Date.now(); scriviStato()
  } else if (x.tipo === 'pezzo' && x.anteprima) {
    void mettiAnteprima(x.nome, x.n, x.glb)
  } else if (x.tipo === 'pezzo') {
    if (!statoEl.classList.contains('lavora')) { void metti(x.nome, x.n, x.glb, giro); return }
    fatti.push(x.nome); if (inCostruzione === x.nome) inCostruzione = ''; scriviStato()
    void metti(x.nome, x.n, x.glb, giro)
  } else if (x.tipo === 'fine') {
    const mio = giro
    // i glb arrivano in ordine ma si caricano in parallelo: i vecchi si tolgono quando i nuovi sono tutti dentro
    const aspetta = () => {
      if (mio !== giro) return
      if (arrivati.size < x.pezzi) { setTimeout(aspetta, 100); return }
      togliVecchi()
      if (primaVolta) { primaVolta = false; inquadra([...pezzi.entries()].filter(([k]) => !k.startsWith('stanza#')).map(([, o]) => o)) }
    }
    aspetta()
    statoEl.classList.remove('lavora'); fatti = []
    statoEl.textContent = x.giaFatta ? '' : `Scena pronta in ${x.secondi.toLocaleString('it-IT')} s`
    if (!x.giaFatta) setTimeout(() => { if (mio === giro && !statoEl.classList.contains('lavora')) statoEl.textContent = '' }, 4000)
  } else if (x.tipo === 'passo') {
    inCostruzione = x.nome; scriviStato()
  } else if (x.tipo === 'avviso') {
    // il motore segnala qualcosa nella scena (es. mobili che si compenetrano): resta finché non si clicca o si rigenera
    avvisa(`⚠ ${x.testo}`, true, true); avv.classList.add('giallo')
  } else if (x.tipo === 'errore') {
    statoEl.classList.remove('lavora'); statoEl.textContent = ''; fatti = []
    giro++; rimettiVecchi()
    avvisa(pezzi.size ? `${x.messaggio}\nResta la scena di prima.` : x.messaggio, true, true)
    if (!pezzi.size) $('#vuoto').textContent = 'Nessuna scena: il motore si è fermato.'
  }
})
// ---------- avanzamento: cosa è già pronto e da quanto lavora (il motore vero impiega 2-3 minuti)
let fatti: string[] = [], inizioGiro = 0, inCostruzione = ''
function scriviStato () {
  if (!statoEl.classList.contains('lavora')) return
  const conti = new Map<string, number>(); for (const f of fatti) conti.set(f, (conti.get(f) ?? 0) + 1)
  const pronti = [...conti].map(([n, k]) => k > 1 ? `${k} ${PLURALI[n] ?? n}` : n).join(', ')
  const s = Math.floor((Date.now() - inizioGiro) / 1000)
  const ora = inCostruzione ? `costruisco: ${inCostruzione} · ` : ''
  statoEl.textContent = `Genero la scena… ${ora}${pronti ? `pronti: ${pronti} · ` : ''}${s} s`
}
const PLURALI: Record<string, string> = { sedia: 'sedie', tavolo: 'tavoli', stanza: 'stanze' }
setInterval(scriviStato, 1000)

// ---------- avvio
const r = await azione<{ scena: Scena; pannello: Pannello }>('scena.leggi', { chiave: CHIAVE })
if (r) {
  sc = r.scena; pannello = r.pannello
  document.title = `Banco della scena · ${sc.nome}`
  disegnaCursori(); disegnaSeme()
  if (r.pannello.avviso) console.info(r.pannello.avviso)
  $('#vuoto').hidden = false
  void azione('scena.genera', { chiave: CHIAVE, anteprima: true })
}
