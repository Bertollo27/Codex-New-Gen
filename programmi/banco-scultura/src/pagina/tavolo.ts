// IL TAVOLO NELLA PAGINA: i modelli da guardare accanto alla scultura (modelli studio e importati), in fila a destra
// di lei, coi piedi a terra. Si accendono, si spengono, si mostrano in creta o coi loro colori, si spostano nella fila.
// I file li legge il programma (tavolo.file); qui si trasformano solo in oggetti della scena.
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { OBJLoader } from 'three/examples/jsm/loaders/OBJLoader.js'
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js'
import { dimenticaAnimazioni, preparaAnimazioni, suona, suonaTutti, tendina, tendinaTutti } from './animazioni.ts'
import type { CartellaStudio, FileModello, ModelloTavolo, Tavolo } from '../laboratorio/tavolo.ts'
import type { Messaggio, Scultura, V3, Versione } from '../forme/ricetta.ts'
import { grigliaPer } from '../motore/griglia.ts'
import { chiedi } from './motore.ts'
import { conNomeVolume, preparaVolume } from './lavoro.ts'
import { S } from './stato.ts'
import { azione, chiama } from './chiamate.ts'
import { $, avvisa, esc } from './stato.ts'
import { busto, cam, ctr, mostra, scena } from './vista.ts'
import { collegaSalvataggio, dimentica, lavoroDi, nonSalvati, preparaRaggi, salva } from './maglia.ts'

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
export async function costruisci (ff: FileModello[]): Promise<THREE.Group> {
  const g = new THREE.Group()
  for (const f of ff) {
    const est = f.nome.toLowerCase().split('.').pop(), buf = f.byte.buffer.slice(f.byte.byteOffset, f.byte.byteOffset + f.byte.byteLength) as ArrayBuffer
    if (est === 'glb' || est === 'gltf') {
      const r = await new GLTFLoader().parseAsync(est === 'gltf' ? new TextDecoder().decode(buf) : buf, '')
      g.add(r.scene); if (r.animations.length) g.userData.animazioni = [...(g.userData.animazioni ?? []), ...r.animations]
    } else if (est === 'obj') g.add(new OBJLoader().parse(new TextDecoder().decode(buf)))
    else if (est === 'stl') {
      const geo = new STLLoader().parse(buf); geo.rotateX(-Math.PI / 2)     // gli stl hanno z in alto, three y
      if (!geo.attributes.normal) geo.computeVertexNormals()
      g.add(new THREE.Mesh(geo, cretaPiena))
    }
  }
  // un glb senza materiale prende quello di riserva del glTF, metallico al massimo: senza riflessi nel banco sembra nero
  // (sparisce sullo sfondo scuro). Il metallo pieno senza mappa diventa opaco: solo nella vista, il file non cambia.
  g.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return
    for (const x of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) if (x.isMeshStandardMaterial && x.metalness > 0.5 && !x.metalnessMap) x.metalness = 0
    m.userData.originale = m.material
  })
  return g
}

/** Le misure di un modello caricato: altezza vera; se è in centimetri o millimetri si porta in metri. */
export function normalizza (g: THREE.Group) {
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
  busto.visible = scultaVisibile && !!S.codice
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
/** Il lato più lungo di ciò che si vede sul tavolo (per la barra dello zoom); 1 m se il tavolo è vuoto. */
export function grandezzaTavolo (): number {
  const b = new THREE.Box3()
  if (busto.visible && busto.geometry.attributes.position) b.expandByObject(busto)
  for (const m of tavolo.modelli) { const c = caricati.get(m.codice); if (c && m.visibile) b.expandByObject(c.gruppo) }
  if (b.isEmpty()) return 1
  const s = b.getSize(new THREE.Vector3()); return Math.max(s.x, s.y, s.z)
}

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
  // molti modelli in fila (es. 9 corpi a braccia aperte, ~12 m) portano la camera oltre il piano lontano: si allarga
  const lontano = Math.max(20, (d + dim.length()) * 1.5)
  if (cam.far !== lontano) { cam.far = lontano; cam.updateProjectionMatrix() }
  ctr.target.copy(centro); cam.position.copy(centro).addScaledVector(dir, d); ctr.update()
}

async function carica (m: ModelloTavolo) {
  if (caricati.has(m.codice)) return
  const ff = await azione<FileModello[]>('tavolo.file', { tavolo: TAVOLO, codice: m.codice }); if (!ff) return
  try {
    const g = await costruisci(ff), { altezza, scala } = normalizza(g)
    preparaRaggi(g); g.name = m.codice; fila.add(g); caricati.set(m.codice, { gruppo: g, altezza, scala })
    setTimeout(() => lavoroDi(g), 50)   // i vertici si saldano subito, così il primo colpo di pennello non aspetta
    preparaAnimazioni(m.codice, g)
    if (m.libreria) dopoCaricato(m, g)
  } catch (e) { avvisa(`«${m.nome}» non si apre: ${(e as Error).message}`, true) }
}

/** Rilegge il tavolo dal programma, carica i modelli nuovi, toglie quelli tolti e ridisegna la fila. */
export async function aggiorna (inquadra = false) {
  const t = await azione<Tavolo>('tavolo.leggi', { tavolo: TAVOLO }); if (!t) return
  tavolo = t
  for (const [c, x] of caricati) if (!t.modelli.some((m) => m.codice === c)) { fila.remove(x.gruppo); caricati.delete(c); dimentica(c); dimenticaAnimazioni(c) }
  elenca()
  for (const m of t.modelli) { await carica(m); vesti(m) }
  await disegnaPezzi(); elenca(); inFila(); void elencaTavoli(); if (inquadra) inquadraTutto()
}
/** La scultura aperta in questa finestra: il tavolo la ricorda per la prossima volta. */
export const sculturaDelTavolo = () => tavolo.scultura
export const ricordaScultura = async (codice: string) => { const t = await azione<Tavolo>('tavolo.scultura', { tavolo: TAVOLO, codice }); if (t) tavolo = t; elenca() }
/** Il gruppo three di un modello del tavolo (per le puntine della scheda) e il modello stesso. */
export const gruppoDi = (codice: string) => caricati.get(codice)?.gruppo
export const modelliTavolo = () => tavolo.modelli
/** La libreria si aggancia qui: cosa fare quando un suo modello si apre e quando si chiede la sua scheda. */
let dopoCaricato: (m: ModelloTavolo, g: THREE.Group) => void = () => {}
let apriScheda: (m: ModelloTavolo) => void = () => {}
export function collegaLibreria (caricato: typeof dopoCaricato, scheda: typeof apriScheda) { dopoCaricato = caricato; apriScheda = scheda }
/** Ciò che sta sul tavolo e non si scolpisce (modelli importati, pezzi separati): per il cursore. */
export const oggettiTavolo = (): THREE.Object3D[] => [fila, ...reti.values()]
/** Dopo che la superficie della scultura cambia, la fila si riallinea (la scultura può allargarsi). */
export const dopoScultura = () => inFila()

const cm = (m: number) => Math.round(m * 100) + ' cm'
function elenca () {
  const nomeDi = (c: string) => S.sculture.find((s) => s.codice === c)?.nome ?? c
  $('#tavolo').innerHTML = (S.codice ? `<li class="scultura"><label><input type="checkbox" data-scultura ${scultaVisibile ? 'checked' : ''}> ${esc(`${S.codice} · ${nomeDi(S.codice)}`)}</label><small>ci lavori adesso</small><span class="r"><button type="button" data-archivia title="Non compare più nel banco (i file restano sul disco). Il tavolo resta senza scultura finché non ne apri o crei una.">Archivia</button></span></li>` : '<li class="scultura"><small>Nessuna scultura su questo tavolo: «Nuova dall\'esempio», «Modello nuovo» o «Scolpisci» accanto a un modello. I modelli si scolpiscono anche direttamente.</small></li>') +
    (tavolo.pezzi ?? []).map((c) => `<li class="scultura" data-p="${esc(c)}"><label><input type="checkbox" data-pv ${pezziSpenti.has(c) ? '' : 'checked'}> ${esc(c)} · ${esc(nomeDi(c))}</label><small>pezzo separato</small>
        <span class="r"><button type="button" data-pa="lavora" title="Lavora su questo pezzo (l'altro resta sul tavolo)">Lavora qui</button><button type="button" data-pa="fondi" title="Fondi questo pezzo nella scultura su cui lavori: diventa una scultura sola">Fondi</button><button type="button" data-pa="togli" title="Toglilo dal tavolo (la scultura resta nell'archivio)">✕</button></span></li>`).join('') +
    tendinaTutti() + tavolo.modelli.map((m, i) => {
      const c = caricati.get(m.codice)
      const livelli = c && m.file.some((f) => f.toLowerCase().endsWith('.livelli.glb')) ? elencoLivelli(c.gruppo) : ''
      return `<li data-c="${esc(m.codice)}"><label title="${esc(m.file.join('\n'))}"><input type="checkbox" data-v ${m.visibile ? 'checked' : ''}> ${esc(m.nome)}</label>
        <small>${c ? cm(c.altezza) + (c.scala !== 1 ? ' · era in ' + (c.scala === 0.01 ? 'cm' : 'mm') : '') : 'si apre…'} · ${m.file.length > 1 ? m.file.length + ' file' : '1 file'}</small>
        <span class="r">${m.libreria ? '<button type="button" data-a="scheda" title="Commenti, voti e archivio di questo modello della libreria">Scheda</button>' : ''}${nonSalvati().includes(m.codice) ? '<button type="button" data-a="salva" class="evidenza" title="Il ritocco col pennello si salva da solo fra pochi secondi: così lo salvi subito">⚠ Salva</button>' : ''}${m.originale ? `<button type="button" data-a="originale" title="Scolpito col pennello (${m.ritocchi ?? 0} salvataggi). Torna al file di partenza, che non è mai stato toccato">↺ Originale</button>` : ''}<button type="button" data-a="scolpisci" title="Ne fa una scultura in argilla, da lavorare con tutti i pennelli (il modello resta com'è)">Scolpisci</button><button type="button" data-a="creta" aria-pressed="${!!m.creta}" title="Mostralo color creta, come la scultura">Creta</button><button type="button" data-a="su" ${i ? '' : 'disabled'} title="Più vicino alla scultura">◀</button><button type="button" data-a="giu" ${i < tavolo.modelli.length - 1 ? '' : 'disabled'} title="Più lontano">▶</button><button type="button" data-a="togli" title="Toglilo dal tavolo (il file resta dov'è)">✕</button></span>${tendina(m.codice)}${livelli}</li>`
    }).join('')
}

/** Un modello diviso dal dissettore (.livelli.glb): un nodo per gruppo (Corpo, Vestito…), sotto una maglia per pezzo.
 *  Ogni livello si accende e si spegne qui (solo nella vista: il file non cambia). */
function elencoLivelli (g: THREE.Group) {
  const gruppi: THREE.Object3D[] = []
  g.children.forEach((sc) => sc.children.forEach((n) => gruppi.push(n)))
  if (!gruppi.length) return ''
  const riga = (o: THREE.Object3D, figli: boolean) => `<label class="livello"><input type="checkbox" data-livello="${o.id}" ${o.visible ? 'checked' : ''}> ${esc(o.name || 'senza nome')}${figli && o.children.length ? ` <small>${o.children.length}</small>` : ''}</label>`
  return `<details class="livelli"><summary>Livelli (${gruppi.length})</summary>${gruppi.map((n) => `<div class="gruppo-livelli">${riga(n, true)}${n.children.length > 1 ? `<details><summary>pezzi</summary>${n.children.map((p) => riga(p, false)).join('')}</details>` : ''}</div>`).join('')}</details>`
}
$('#tavolo').addEventListener('change', (e) => {
  const el = e.target as HTMLInputElement
  if (el.dataset.animTutti != null) { suonaTutti(el.value); elenca(); return }
  if (el.dataset.anim) { suona(el.dataset.anim, el.value); return }
  if (el.dataset.livello) { const o = fila.getObjectById(Number(el.dataset.livello)); if (o) o.visible = el.checked; return }
  if (el.dataset.pv != null) { const c = el.closest<HTMLElement>('li[data-p]')!.dataset.p!; if (el.checked) pezziSpenti.delete(c); else pezziSpenti.add(c); disegnaPezzi(); return }
  if (el.dataset.scultura != null) { scultaVisibile = el.checked; localStorage.setItem(chiaveVisibile, el.checked ? 'si' : 'no'); inFila(); return }
  const c = el.closest<HTMLElement>('li[data-c]')?.dataset.c; if (!c) return
  void azione('tavolo.cambia', { tavolo: TAVOLO, codice: c, visibile: el.checked }).then(() => aggiorna())
})
$('#tavolo').addEventListener('click', (e) => {
  if ((e.target as HTMLElement).closest('button[data-archivia]')) { void archiviaScultura(); return }
  const bp = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-pa]')
  if (bp) { const c = bp.closest<HTMLElement>('li[data-p]')!.dataset.p!; void azionePezzo(c, bp.dataset.pa!); return }
  const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-a]'); if (!b) return
  const c = b.closest<HTMLElement>('li[data-c]')!.dataset.c!, m = tavolo.modelli.find((x) => x.codice === c)!
  const fatto = () => aggiorna()
  if (b.dataset.a === 'scolpisci') { void scolpisci(m); return }
  if (b.dataset.a === 'scheda') { apriScheda(m); return }
  if (b.dataset.a === 'salva') { void salva(c); return }
  if (b.dataset.a === 'originale') {
    if (!confirm(`Torno al file di partenza di «${m.nome}»? I ritocchi col pennello restano salvati nel banco, ma il modello sul tavolo torna com'era.`)) return
    void azione('tavolo.originale', { tavolo: TAVOLO, codice: c }).then(() => { const x = caricati.get(c); if (x) { fila.remove(x.gruppo); caricati.delete(c) } dimentica(c); return aggiorna() }); return
  }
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

// ---------- gli altri tavoli: si riaprono dalla tendina (ogni tavolo nella sua scheda)
async function elencaTavoli () {
  const tt = await azione<{ codice: string; nome?: string; modelli: string[] }[]>('tavolo.riassunto'); if (!tt) return
  $('#tavoli').innerHTML = tt.map((t) => `<option value="${esc(t.codice)}" ${t.codice === TAVOLO ? 'selected' : ''}>${t.nome ? esc(t.nome) + ' · ' : ''}${esc(t.codice)}${t.modelli.length ? ' · ' + esc(t.modelli.slice(0, 3).join(', ')) + (t.modelli.length > 3 ? '…' : '') : ' · vuoto'}</option>`).join('')
}
$('#tavoli').addEventListener('focus', () => void elencaTavoli())
$('#tavoli').addEventListener('change', (e) => {
  const t = (e.target as HTMLSelectElement).value; (e.target as HTMLSelectElement).value = TAVOLO
  if (t !== TAVOLO) void chiama(() => window.scultura.apriTavolo(t))
})

// ---------- pezzi separati: altre sculture sullo stesso tavolo, ognuna la sua rete; si fondono quando si vuole
let pezziSpenti = new Set<string>()
const reti = new Map<string, THREE.Mesh>()
const cretaPezzi = new THREE.MeshStandardMaterial({ color: '#b9a488', roughness: 0.85, metalness: 0 })
let apriScultura: (codice: string) => Promise<void> = async () => {}
let modificata: () => boolean = () => false
/** La pagina dice come aprire una scultura e se ci sono modifiche non salvate (per non perderle cambiando pezzo). */
export function collegaSculture (apri: typeof apriScultura, mod: typeof modificata, arch: () => Promise<void>) { apriScultura = apri; modificata = mod; archiviaScultura = arch }
let archiviaScultura: () => Promise<void> = async () => {}
/** Il tavolo resta senza scultura (dopo «Archivia»). */
export const senzaSculturaSulTavolo = async () => { const t = await azione<Tavolo>('tavolo.scultura', { tavolo: TAVOLO, codice: null }); if (t) tavolo = t; elenca(); inFila() }

async function disegnaPezzi () {
  const pp = tavolo.pezzi ?? []
  for (const [c, m] of reti) if (!pp.includes(c)) { scena.remove(m); m.geometry.dispose(); reti.delete(c) }
  for (const c of pp) {
    let m = reti.get(c)
    if (!m) {
      const a = await azione<{ scultura: Scultura; versioni: Versione[]; chat: Messaggio[] }>('scultura.apri', { codice: c }); if (!a) continue
      const v = [...a.versioni].reverse().find((x) => !x.annullata)!; await preparaVolume(c, v.ricetta)
      const r = await chiedi({ op: 'fantasma', ricetta: conNomeVolume(c, v.ricetta), tratti: v.tratti }); if (!r?.rete) continue
      m = new THREE.Mesh(new THREE.BufferGeometry(), cretaPezzi); mostra(r.rete, m.geometry); m.name = c; scena.add(m); reti.set(c, m)
    }
    m.visible = !pezziSpenti.has(c)
  }
}
async function cambiaPezzi (pp: string[]) { const t = await azione<Tavolo>('tavolo.pezzi', { tavolo: TAVOLO, pezzi: pp }); if (t) { tavolo = t; elenca(); await disegnaPezzi() } }
async function azionePezzo (c: string, a: string) {
  const pp = tavolo.pezzi ?? []
  if (a === 'togli') { await cambiaPezzi(pp.filter((x) => x !== c)); return }
  if (modificata()) { avvisa('Prima salva la versione della scultura su cui lavori (o annulla le modifiche).', true); return }
  if (a === 'lavora') {
    const prima = S.codice
    await apriScultura(c); await cambiaPezzi([...pp.filter((x) => x !== c), prima]); return
  }
  if (a === 'fondi') {
    const v = await azione<Versione>('scultura.fondi', { codice: S.codice, altra: c }); if (!v) return
    await cambiaPezzi(pp.filter((x) => x !== c)); await apriScultura(S.codice); avvisa(`Fuso: v${v.n} di ${S.codice}`)
  }
}

/** «Scolpisci»: il modello importato diventa argilla in una scultura nuova, che prende il posto di lavoro. */
async function scolpisci (m: ModelloTavolo) {
  if (modificata()) { avvisa('Prima salva la versione della scultura su cui lavori (o annulla le modifiche).', true); return }
  const c = caricati.get(m.codice); if (!c) return
  const at = $('#attesa'); at.hidden = false; at.textContent = `Trasformo «${m.nome}» in argilla…`
  try {
    const g = c.gruppo, pos = g.position.clone(); g.position.set(0, 0, 0); g.updateMatrixWorld(true)
    const pezzi: number[][] = []; let n = 0
    g.traverse((o) => {
      const me = o as THREE.Mesh; if (!me.isMesh) return
      const geo = me.geometry, p = geo.attributes.position, idx = geo.index, v = new THREE.Vector3(), out: number[] = []
      const t = idx ? idx.count : p.count
      for (let i = 0; i < t; i++) { v.fromBufferAttribute(p, idx ? idx.getX(i) : i).applyMatrix4(me.matrixWorld); out.push(v.x, -v.z, v.y) }
      pezzi.push(out); n += out.length
    })
    g.position.copy(pos); g.updateMatrixWorld(true)
    const tri = new Float32Array(n); let o = 0; for (const x of pezzi) { tri.set(x, o); o += x.length }
    const lo: V3 = [Infinity, Infinity, Infinity], hi: V3 = [-Infinity, -Infinity, -Infinity]
    for (let i = 0; i < tri.length; i += 3) for (let a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], tri[i + a]); hi[a] = Math.max(hi[a], tri[i + a]) }
    const sp: V3 = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]          // in mezzo, coi piedi a 0
    for (let i = 0; i < tri.length; i += 3) for (let a = 0; a < 3; a++) tri[i + a] -= sp[a]
    const L: V3 = [lo[0] - sp[0], lo[1] - sp[1], 0], H: V3 = [hi[0] - sp[0], hi[1] - sp[1], hi[2] - sp[2]]
    const passo = 0.005, griglia = grigliaPer(L, H, passo)
    at.textContent = `Trasformo «${m.nome}» in argilla: ${Math.round(tri.length / 9000)} mila triangoli su ${griglia.n.join(' × ')} punti…`
    const r = await chiedi({ op: 'volume', tri, griglia }); if (!r?.volume) return
    const s = await azione<Scultura>('scultura.daModello', { nome: m.nome, lo: L, hi: H, passo, volume: new Uint8Array(r.volume.buffer), da: m.file.join(' · ') }); if (!s) return
    S.sculture = (await azione<Scultura[]>('scultura.elenco')) ?? S.sculture
    if (!scultaVisibile) { scultaVisibile = true; localStorage.setItem(chiaveVisibile, 'si') }
    await apriScultura(s.codice); avvisa(`«${m.nome}» è argilla: ${s.codice}. Il modello importato resta sul tavolo per confronto.`)
  } catch (e) { avvisa(`«${m.nome}» non si trasforma: ${(e as Error).message}`, true) } finally { at.hidden = true; at.textContent = 'Un momento…' }
}

/** Un modello nuovo: un blocco o una sfera da scolpire, simmetrico (corpi) o no (oggetti). Può restare un pezzo a sé. */
$('#fNuovo').addEventListener('submit', async (e) => {
  e.preventDefault()
  if (modificata()) { avvisa('Prima salva la versione della scultura su cui lavori (o annulla le modifiche).', true); return }
  const f = e.target as HTMLFormElement, d = new FormData(f), separato = d.get('separato') === 'si'
  const s = await azione<Scultura>('scultura.nuovoModello', { nome: String(d.get('nome') || 'Modello nuovo'), altezza: Number(d.get('altezza')) / 100, simmetrica: d.get('simmetrica') === 'si', forma: d.get('forma') })
  if (!s) return
  S.sculture = (await azione<Scultura[]>('scultura.elenco')) ?? S.sculture
  const prima = S.codice
  await apriScultura(s.codice)
  if (separato && prima) await cambiaPezzi([...(tavolo.pezzi ?? []), prima])
  ;(f.closest('details') as HTMLDetailsElement).open = false
  avvisa(separato ? `${s.codice}: pezzo nuovo; quello di prima resta sul tavolo, separato. «Fondi» li unisce.` : `${s.codice}: modello nuovo`)
})

// il ritocco di un modello scolpito direttamente: «⚠ Salva» finché non è sul disco
collegaSalvataggio(TAVOLO, (codice, stato) => { if (stato === 'salvato') void aggiorna(); else elenca(); if (stato === 'salvato') avvisa(`Ritocco di ${tavolo.modelli.find((m) => m.codice === codice)?.nome ?? codice} salvato nel banco`) })

/** All'apertura della finestra: tavolo, altri tavoli e modelli studio. */
export async function avviaTavolo () { await elencaTavoli(); await sfoglia(); await aggiorna(true) }
