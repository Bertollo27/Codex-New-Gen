// LA LIBRERIA NELLA PAGINA: i nostri modelli originali, tipo per tipo. Passando col cursore si vede l'anteprima; un clic
// mette il modello sul tavolo; ⤓ lo archivia (non compare più, i file restano). La scheda di un modello della libreria
// raccoglie commenti (sul modello o su un punto, con la puntina), voti generali o del punto, e l'archivio.
import * as THREE from 'three'
import type { Commento, Libreria, Scheda } from '../laboratorio/libreria.ts'
import type { FileModello, ModelloTavolo } from '../laboratorio/tavolo.ts'
import { azione } from './chiamate.ts'
import { $, avvisa, esc } from './stato.ts'
import { TAVOLO, aggiorna, collegaLibreria, costruisci, gruppoDi, modelliTavolo, normalizza } from './tavolo.ts'
import { cam, colpo, ctr, rend } from './vista.ts'

let lib: Libreria | null = null
let filtro = localStorage.getItem('libreria.filtro') ?? 'attivi'
let cerca = ''
const anteprime = new Map<string, string>()          // cartella → indirizzo blob dell'immagine

// ---------- l'elenco
export async function sfogliaLibreria () {
  const l = await azione<Libreria>('libreria.sfoglia', { parte: 'originali' }); if (!l) return
  lib = l; disegna()
}
function disegna () {
  const el = $('#libreria')
  if (!lib) { el.innerHTML = ''; return }
  if (!lib.esiste) { el.innerHTML = `<small class="tenue">La libreria non c'è ancora: ${esc(lib.radice)}\\originali</small>`; return }
  const archiviati = lib.voci.filter((v) => v.archiviato).length
  $('#libFiltro').querySelector<HTMLOptionElement>('option[value=archiviati]')!.textContent = `Archiviati (${archiviati})`
  const q = cerca.toLowerCase()
  const voci = lib.voci.filter((v) => (filtro === 'tutti' || (filtro === 'archiviati') === v.archiviato) && (!q || v.nome.toLowerCase().includes(q) || v.tipo.includes(q)))
  if (!voci.length) { el.innerHTML = `<small class="tenue">${filtro === 'archiviati' ? 'Nessun modello archiviato' : 'Nessun modello'}${q ? ' con questo nome' : ''}</small>`; return }
  el.innerHTML = lib.tipi.filter((t) => voci.some((v) => v.tipo === t)).map((t) => {
    const vv = voci.filter((v) => v.tipo === t)
    return `<details ${localStorage.getItem('libreria.chiuso.' + t) ? '' : 'open'} data-tipo="${esc(t)}"><summary>${esc(t.charAt(0).toUpperCase() + t.slice(1).replace(/-/g, ' '))} <small>${vv.length}</small></summary>
      ${vv.map((v) => `<div class="voce${v.archiviato ? ' archiviato' : ''}" data-c="${esc(v.cartella)}">
        <button type="button" class="nome" title="Mettilo sul tavolo">${esc(v.nome)}</button>
        <small class="meta">${v.daConvertire ? '<span title="Non è ancora nel nostro formato (.glb): si converte da solo quando lo apri">⟳</span> ' : ''}${v.voto ? '★' + v.voto : ''}${v.commenti ? ` 💬${v.commenti}` : ''}</small>
        <button type="button" class="piccolo" data-a="${v.archiviato ? 'ripristina' : 'archivia'}" title="${v.archiviato ? 'Rimettilo fra i modelli da guardare' : 'Archivialo: non compare più nel banco (i file restano, come rimando)'}">${v.archiviato ? '↺' : '⤓'}</button>
      </div>`).join('')}</details>`
  }).join('')
}
const voce = (c: string) => lib?.voci.find((v) => v.cartella === c)

$('#libFiltro').addEventListener('change', (e) => { filtro = (e.target as HTMLSelectElement).value; localStorage.setItem('libreria.filtro', filtro); disegna() })
;($('#libFiltro') as HTMLSelectElement).value = filtro
$('#libCerca').addEventListener('input', (e) => { cerca = (e.target as HTMLInputElement).value.trim(); disegna() })
$('#bLibAggiorna').addEventListener('click', () => void sfogliaLibreria())
$('#libreria').addEventListener('toggle', (e) => {
  const d = e.target as HTMLDetailsElement; if (!d.dataset?.tipo) return
  if (d.open) localStorage.removeItem('libreria.chiuso.' + d.dataset.tipo); else localStorage.setItem('libreria.chiuso.' + d.dataset.tipo, '1')
}, true)
$('#libreria').addEventListener('click', async (e) => {
  const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button'); if (!b) return
  const c = b.closest<HTMLElement>('.voce')?.dataset.c; if (!c) return
  nascondiAnteprima()
  if (b.dataset.a === 'archivia' || b.dataset.a === 'ripristina') { await archivia(c, b.dataset.a === 'archivia'); return }
  if (b.closest('.voce')?.querySelector('.meta span')) avvisa('Lo converto nel nostro formato (.glb): la prima volta ci vuole qualche secondo')
  const m = await azione<ModelloTavolo>('libreria.metti', { tavolo: TAVOLO, cartella: c })
  if (m) { avvisa(`«${m.nome}» è sul tavolo`); await aggiorna(true); apriScheda(m) }
})

async function archivia (c: string, si: boolean) {
  const s = await azione<Scheda>('libreria.archivia', { cartella: c, archiviato: si }); if (!s) return
  if (si) {   // archiviato = non compare più nel banco: si toglie anche dai tavoli di questa finestra
    for (const m of modelliTavolo().filter((x) => x.libreria === c)) await azione('tavolo.togli', { tavolo: TAVOLO, codice: m.codice })
    if (aperta === c) chiudiScheda()
    await aggiorna()
  }
  avvisa(si ? `«${voce(c)?.nome ?? c}» archiviato: lo ritrovi in «Archiviati»` : `«${voce(c)?.nome ?? c}» è di nuovo fra i modelli da guardare`)
  await sfogliaLibreria()
}

// ---------- l'anteprima: un'immagine fatta una volta sola, quando il modello si apre la prima volta
const finestrella = $('#anteprima')
let sopra = ''
$('#libreria').addEventListener('mouseover', (e) => {
  const r = (e.target as HTMLElement).closest<HTMLElement>('.voce'); if (!r || r.dataset.c === sopra) return
  sopra = r.dataset.c!; void mostraAnteprima(r, sopra)
})
$('#libreria').addEventListener('mouseleave', () => nascondiAnteprima())
function nascondiAnteprima () { sopra = ''; finestrella.hidden = true }
async function mostraAnteprima (riga: HTMLElement, c: string) {
  const v = voce(c); if (!v) return
  let url = anteprime.get(c)
  if (!url && v.anteprima) {
    const b = await azione<Uint8Array | null>('libreria.anteprima', { cartella: c })
    if (b) { url = URL.createObjectURL(new Blob([b as BlobPart], { type: 'image/webp' })); anteprime.set(c, url) }
  }
  if (sopra !== c) return
  const r = riga.getBoundingClientRect()
  finestrella.innerHTML = `${url ? `<img src="${url}" alt="">` : '<div class="vuota">Anteprima non ancora fatta: si fa da sola quando lo apri</div>'}
    <b>${esc(v.nome)}</b><small>${esc(v.tipo.replace(/-/g, ' '))} · ${v.file.length} file${v.voto ? ' · ★' + v.voto : ''}${v.commenti ? ` · ${v.commenti} commenti` : ''}${v.punti ? ` (${v.punti} su punti)` : ''}</small>`
  finestrella.style.left = `${r.right + 8}px`; finestrella.style.top = `${Math.min(innerHeight - 290, Math.max(8, r.top - 40))}px`
  finestrella.hidden = false
}

let disegnatore: THREE.WebGLRenderer | null = null
/** La foto del modello da tre quarti, 320 px, WebP: con un disegnatore a parte, la vista non si tocca. */
async function fotoDi (g: THREE.Object3D): Promise<Uint8Array> {
  disegnatore ??= new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })
  disegnatore.setSize(320, 320, false)
  const sc = new THREE.Scene(); sc.background = new THREE.Color('#1d2027')
  sc.add(new THREE.HemisphereLight('#f4efe6', '#3a3530', 1.6))
  const luce = new THREE.DirectionalLight('#ffffff', 1.8); luce.position.set(2, 4, 3); sc.add(luce)
  const copia = g.clone(true); copia.position.set(0, 0, 0); copia.visible = true; copia.traverse((o) => { if (o.userData.puntina) o.visible = false })
  sc.add(copia); copia.updateMatrixWorld(true)
  const b = new THREE.Box3().setFromObject(copia), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3())
  const k = new THREE.PerspectiveCamera(30, 1, 0.01, 10000), raggio = Math.max(s.x, s.y, s.z) / 2 || 1
  k.position.copy(c).add(new THREE.Vector3(0.55, 0.25, 1).normalize().multiplyScalar(raggio / Math.tan(THREE.MathUtils.degToRad(15)) * 1.05))
  k.near = raggio / 100; k.far = raggio * 20; k.updateProjectionMatrix(); k.lookAt(c)
  disegnatore.render(sc, k)
  const blob = await new Promise<Blob | null>((ok) => disegnatore!.domElement.toBlob(ok, 'image/webp', 0.85))
  sc.remove(copia)
  if (!blob) throw new Error('foto non riuscita')
  return new Uint8Array(await blob.arrayBuffer())
}
async function salvaFoto (c: string, g: THREE.Object3D) {
  try {
    const byte = await fotoDi(g)
    if (await azione('libreria.salvaAnteprima', { cartella: c, byte })) { anteprime.delete(c); const v = voce(c); if (v) v.anteprima = true }
  } catch (e) { avvisa(`Anteprima di «${c}» non riuscita: ${(e as Error).message}`, true) }
}

/** Tutte le anteprime che mancano, una per volta (i modelli oltre 150 MB si fotografano quando si aprono). */
$('#bLibAnteprime').addEventListener('click', async () => {
  const mancano = (lib?.voci ?? []).filter((v) => !v.anteprima && !v.archiviato)
  if (!mancano.length) { avvisa('Tutte le anteprime ci sono già'); return }
  let n = 0
  for (const v of mancano) {
    avvisa(`Anteprime: ${++n} di ${mancano.length} · ${v.nome}`)
    const ff = await azione<FileModello[]>('libreria.file', { cartella: v.cartella }); if (!ff) continue
    if (ff.reduce((a, f) => a + f.byte.length, 0) > 150 * 1024 * 1024) continue
    try {
      const g = await costruisci(ff); normalizza(g); await salvaFoto(v.cartella, g)
      g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.geometry.dispose() })
    } catch (e) { avvisa(`«${v.nome}» non si apre: ${(e as Error).message}`, true) }
  }
  avvisa(`Anteprime fatte: ${mancano.length}`); await sfogliaLibreria()
})

// ---------- la scheda di un modello: commenti, voti, puntine, archivio
let aperta = ''                // cartella della scheda aperta
let codiceAperto = ''          // il modello del tavolo a cui si riferisce
let scheda: Scheda | null = null
let attesaPunto = false
let puntoNuovo: [number, number, number] | null = null
const puntine = new Map<string, THREE.Group>()       // codice del modello sul tavolo → le sue puntine
const palla = new THREE.SphereGeometry(1, 16, 12)
const matPunto = new THREE.MeshBasicMaterial({ color: '#e0b84a', depthTest: false, transparent: true, opacity: 0.95 })
const matNuovo = new THREE.MeshBasicMaterial({ color: '#7fc4ff', depthTest: false, transparent: true, opacity: 0.95 })
const matScelto = new THREE.MeshBasicMaterial({ color: '#ff7a59', depthTest: false, transparent: true, opacity: 1 })

function apriScheda (m: ModelloTavolo) {
  if (!m.libreria) return
  aperta = m.libreria; codiceAperto = m.codice; attesaPunto = false; puntoNuovo = null
  void azione<Scheda>('libreria.scheda', { cartella: aperta }).then((s) => { if (s) { scheda = s; disegnaScheda() } })
}
function chiudiScheda () { aperta = ''; codiceAperto = ''; scheda = null; attesaPunto = false; puntoNuovo = null; $('#scheda').hidden = true; disegnaPuntine() }

const quando = (q: string) => new Date(q).toLocaleString('it-IT', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
const stelle = (v: number | undefined, dato: string) => [1, 2, 3, 4, 5].map((n) => `<button type="button" class="stella" data-${dato}="${n}" aria-pressed="${!!v && n <= v}" title="${n} su 5${v === n ? ' (di nuovo per togliere)' : ''}">★</button>`).join('')
function disegnaScheda () {
  const el = $('#scheda'); if (!scheda || !aperta) { el.hidden = true; return }
  const v = voce(aperta), nome = v?.nome ?? aperta.split('/').pop()
  el.hidden = false
  el.innerHTML = `<div class="testa"><b>${esc(nome)}</b><button type="button" class="piccolo" data-s="chiudi" title="Chiudi la scheda">✕</button></div>
    <small class="tenue">${esc(aperta)}</small>
    <div class="riga">Voto <span class="stelle">${stelle(scheda.voto, 'voto')}</span></div>
    <ul class="commenti">${scheda.commenti.length ? scheda.commenti.map((c) => `<li data-id="${c.id}">
      ${c.punto ? `<button type="button" class="piccolo" data-s="vai" title="Guarda il punto">📍</button>` : ''}${c.voto ? `<b class="v">★${c.voto}</b>` : ''} ${esc(c.testo)}
      <small>${quando(c.quando)}</small><button type="button" class="piccolo togli" data-s="togli" title="Togli il commento">✕</button></li>`).join('') : '<li class="tenue">Nessun commento</li>'}</ul>
    <textarea id="schedaTesto" rows="2" placeholder="Un commento sul modello, o su un punto con la puntina"></textarea>
    <div class="riga"><button type="button" data-s="punto" aria-pressed="${attesaPunto || !!puntoNuovo}" title="Poi clicca sul modello: il commento sarà su quel punto">📍 ${puntoNuovo ? 'Punto scelto' : attesaPunto ? 'Clicca sul modello…' : 'Su un punto'}</button>
      <span class="stelle piccole" title="Voto di questo commento (facoltativo)">${stelle(votoNuovo, 'vn')}</span></div>
    <div class="riga"><button type="button" class="pieno" data-s="commenta">Commenta</button><button type="button" data-s="archivia" title="Non compare più nel banco; i file restano">Archivia</button></div>`
  disegnaPuntine()
}
let votoNuovo: number | undefined
$('#scheda').addEventListener('click', async (e) => {
  const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button'); if (!b || !aperta) return
  if (b.dataset.voto) { const n = Number(b.dataset.voto); const s = await azione<Scheda>('libreria.vota', { cartella: aperta, voto: scheda?.voto === n ? null : n }); if (s) { scheda = s; disegnaScheda(); void sfogliaLibreria() } return }
  if (b.dataset.vn) { const n = Number(b.dataset.vn); votoNuovo = votoNuovo === n ? undefined : n; tieniTesto(disegnaScheda); return }
  switch (b.dataset.s) {
    case 'chiudi': chiudiScheda(); return
    case 'archivia': await archivia(aperta, true); return
    case 'punto': attesaPunto = !attesaPunto && !puntoNuovo; puntoNuovo = null; tieniTesto(disegnaScheda); return
    case 'commenta': {
      const t = ($('#schedaTesto') as HTMLTextAreaElement).value.trim()
      const s = await azione<Scheda>('libreria.commenta', { cartella: aperta, testo: t, voto: votoNuovo ?? null, punto: puntoNuovo })
      if (s) { scheda = s; votoNuovo = undefined; puntoNuovo = null; attesaPunto = false; disegnaScheda(); void sfogliaLibreria() }
      return
    }
    case 'togli': { const id = Number(b.closest<HTMLElement>('li')!.dataset.id); const s = await azione<Scheda>('libreria.togliCommento', { cartella: aperta, id }); if (s) { scheda = s; disegnaScheda(); void sfogliaLibreria() } return }
    case 'vai': { const id = Number(b.closest<HTMLElement>('li')!.dataset.id); guardaPunto(scheda!.commenti.find((c) => c.id === id)!); return }
  }
})
/** Ridisegnare la scheda non deve perdere il commento che si sta scrivendo. */
function tieniTesto (f: () => void) { const t = ($('#schedaTesto') as HTMLTextAreaElement | null)?.value ?? ''; f(); const n = $('#schedaTesto') as HTMLTextAreaElement | null; if (n) n.value = t }

function disegnaPuntine () {
  for (const [c, g] of puntine) { g.parent?.remove(g); puntine.delete(c) }
  if (!scheda || !codiceAperto) return
  const m = gruppoDi(codiceAperto); if (!m) return
  const g = new THREE.Group(); g.userData.puntina = true
  const r = 0.02 / (m.scale.x || 1)           // puntine di 2 cm, qualunque sia l'unità del modello
  const metti = (p: [number, number, number], mat: THREE.Material, id?: number) => {
    const s = new THREE.Mesh(palla, mat); s.position.set(...p); s.scale.setScalar(r); s.renderOrder = 10; s.userData.puntina = true; if (id) s.userData.id = id; g.add(s)
  }
  for (const c of scheda.commenti) if (c.punto) metti(c.punto, matPunto, c.id)
  if (puntoNuovo) metti(puntoNuovo, matNuovo)
  m.add(g); puntine.set(codiceAperto, g)
}
function guardaPunto (c: Commento) {
  const m = gruppoDi(codiceAperto); if (!m || !c.punto) return
  const p = m.localToWorld(new THREE.Vector3(...c.punto)), d = cam.position.clone().sub(ctr.target)
  ctr.target.copy(p); cam.position.copy(p).add(d.setLength(Math.min(d.length(), 0.9))); ctr.update()
  puntine.get(codiceAperto)?.children.forEach((s) => { (s as THREE.Mesh).material = s.userData.id === c.id ? matScelto : matPunto })
}

// la puntina: il clic dopo «Su un punto» cade sul modello della scheda e non arriva agli strumenti
rend.domElement.addEventListener('pointerdown', (e) => {
  if (!attesaPunto || e.button !== 0) return
  const m = gruppoDi(codiceAperto); if (!m) return
  const h = colpo(e, [m], true); if (!h) return
  e.stopImmediatePropagation(); e.preventDefault()
  const p = m.worldToLocal(h.point.clone())
  puntoNuovo = [p.x, p.y, p.z]; attesaPunto = false; tieniTesto(disegnaScheda); ($('#schedaTesto') as HTMLTextAreaElement).focus()
}, true)

collegaLibreria((m, g) => {
  if (!m.libreria) return
  const v = voce(m.libreria)
  if (lib && !v?.anteprima) void salvaFoto(m.libreria, g).then(() => void sfogliaLibreria())
  if (aperta === m.libreria && codiceAperto === m.codice) disegnaPuntine()
}, apriScheda)
