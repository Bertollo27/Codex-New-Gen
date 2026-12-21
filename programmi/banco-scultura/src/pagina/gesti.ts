// I GESTI SUL MODELLO: dal mouse alle pennellate (con lo specchio), alle maniglie delle masse, all'estrusore, a «Stira»,
// alle puntine della chat e al righello. Ogni pennellata è un dato: lo stesso che Claude può mandare per script.
import * as THREE from 'three'
import type { Pennellata, Tratto, V3 } from '../forme/ricetta.ts'
import { specchio } from '../motore/campo.ts'
import { masseVicine } from '../motore/masse.ts'
import { S, $, avvisa, trova } from './stato.ts'
import { I, PENNELLI } from './strumenti.ts'
import { modelliTavolo, oggettiTavolo } from './tavolo.ts'
import { aT, busto, colpo, ctr, cursore, daT, gruppo, normaleDati, pianoVista, rend, suPiano, cam } from './vista.ts'
import { aggiungi, anteprima, conferma, inizia, ricalcola, segnaModifica } from './lavoro.ts'
import { maniglie, muoviManiglia, scegli } from './masse.ts'
import { anteprimaModello, fineGesto, iniziaGesto, lavoroDi, modelloDi, pennellaModello, segnaUltimo } from './maglia.ts'
import { disegnaSegni, mostraAllegato } from './chat.ts'
import { disegnaMisure, elencaMisure, righello } from './misure.ts'

const fisso = (v: number[], c = 4) => v.map((x) => +x.toFixed(c)) as V3
// sui modelli importati lo specchio lo fa maglia.ts, sul centro del modello: qui si manda la pennellata sola
const conSpecchio = (d: Pennellata, simm: boolean, p: V3) => (simm && !modello && Math.abs(p[0]) > 0.01 ? [d, specchio(d)] : [d])
/** Il modello importato su cui si sta scolpendo (null = la scultura in argilla). */
type Lavoro = Exclude<ReturnType<typeof lavoroDi>, string>
let modello: Lavoro | null = null
/** Dati (z su, davanti −y) → three, per i modelli importati che vivono nella scena così come sono. */
const aThree = (d: Pennellata): Pennellata => {
  const t = (v: V3) => aT(...v).toArray() as V3, o: Pennellata = { ...d, p: t(d.p) }
  if (d.n) o.n = t(d.n); if (d.dir) o.dir = t(d.dir); if (d.v) o.v = t(d.v); if (d.q) o.q = t(d.q); if (d.zona) o.zona = d.zona.map(t)
  return o
}
const simmAttiva = () => !!I().simm
// gli stessi verbi per la scultura e per un modello importato
function aggiungiSu (tr: Tratto, d: Pennellata[]) { if (modello) { tr.push(...d); pennellaModello(d.map(aThree), simmAttiva()) } else aggiungi(tr, d) }
function anteprimaSu (tr: Tratto, simm = simmAttiva()) { if (modello) anteprimaModello(tr.map(aThree), simm); else anteprima(tr) }
function confermaSu (tr: Tratto, simm = simmAttiva()) { if (modello) { if (tr.length) anteprimaModello(tr.map(aThree), simm); fineGesto() } else conferma(tr) }
function iniziaSu () { if (modello) iniziaGesto(modello); else inizia() }
/** Il colpo del mouse dove si lavora adesso (la scultura o il modello importato). */
const colpoSu = (e: PointerEvent) => modello ? colpo(e, [modello.gruppo], true) : colpo(e)
const normaleDi = (h: THREE.Intersection) => daT(h.face!.normal.clone().transformDirection(h.object.matrixWorld))
const el = rend.domElement
type Gesto =
  | { tipo: 'gira' | 'nulla' }
  | { tipo: 'clic' | 'misura'; x: number; y: number; p: V3 }
  | { tipo: 'stira-punto'; x: number; y: number; p: V3; n: V3 }
  | { tipo: 'pennello'; tr: Tratto; ultimo: V3 }
  | { tipo: 'tira' | 'proboscide'; tr: Tratto; p: V3; piano: THREE.Plane; da: THREE.Vector3 }
  | { tipo: 'zona' }
  | { tipo: 'estrudi'; da: THREE.Vector3; sposta: number }
  | { tipo: 'stira'; base: THREE.Vector3; piano: THREE.Plane; v: V3 }
  | { tipo: 'maniglia-massa'; o: THREE.Object3D; piano: THREE.Plane; da: THREE.Vector3 }
  | { tipo: 'freccia'; a: V3; an: V3; b?: V3; masse?: string[] }
let gesto: Gesto | null = null

// ---------- zona dell'estrusore e punti di «Stira»
const zonaG = gruppo(), stiraG = gruppo(), oroT = new THREE.MeshBasicMaterial({ color: '#d6a64a', transparent: true, opacity: 0.35, depthTest: false })
let zona: number[][] = [], frecciaZona: THREE.Mesh | null = null, puntiStira: number[][] = [], manigliaStira: THREE.Mesh | null = null
export function pulisciZone () { zona = []; zonaG.clear(); frecciaZona = null; puntiStira = []; disegnaStira() }
function aggiungiZona (p: V3, n: V3) {
  const r = I('zona').raggio / 100
  if (zona.some((q) => Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]) < r * 0.35)) return
  zona.push([...p, ...n]); const s = new THREE.Mesh(new THREE.CircleGeometry(r * 0.55, 20), oroT); s.position.copy(aT(...p)); s.lookAt(aT(p[0] + n[0], p[1] + n[1], p[2] + n[2])); s.renderOrder = 4; zonaG.add(s)
}
const media = (pp: number[][], i0: number) => [0, 1, 2].map((i) => pp.reduce((s, q) => s + q[i0 + i], 0) / pp.length) as V3
function piazzaFreccia () {
  if (frecciaZona) zonaG.remove(frecciaZona)
  const c = media(zona, 0), n = media(zona, 3), l = Math.hypot(...n), nn = n.map((v) => v / l) as V3, dir = aT(...nn).normalize()
  frecciaZona = new THREE.Mesh(new THREE.SphereGeometry(0.016, 12, 8), new THREE.MeshBasicMaterial({ color: '#d6a64a', depthTest: false }))
  frecciaZona.position.copy(aT(...c)).addScaledVector(dir, 0.09); frecciaZona.renderOrder = 8
  const o = new THREE.ArrowHelper(dir, dir.clone().multiplyScalar(-0.09), 0.09, 0xd6a64a, 0.03, 0.022); o.traverse((x) => { const m = (x as THREE.Mesh).material as THREE.Material | undefined; if (m) { m.depthTest = false; x.renderOrder = 7 } })
  frecciaZona.add(o); frecciaZona.userData = { n: nn, base: frecciaZona.position.clone() }; zonaG.add(frecciaZona)
}
function estrusione (t: number): Tratto {
  const v = I('zona'), n = frecciaZona!.userData.n as V3
  const d: Pennellata = { t: 'maniglia', p: fisso(zona[0].slice(0, 3)), r: v.raggio / 100, sf: v.sfumatura / 100, f: 1, v: fisso(n.map((x) => x * t)), zona: zona.map((q) => fisso(q.slice(0, 3))) }
  return conSpecchio(d, v.simm && zona.some((q) => Math.abs(q[0]) > 0.01), [1, 0, 0])
}
export function disegnaStira () {
  stiraG.clear(); manigliaStira = null; if (!puntiStira.length) return
  const oro = new THREE.MeshBasicMaterial({ color: '#d6a64a', depthTest: false }), r = I('stira').raggio / 100
  for (const q of puntiStira) {
    const s = new THREE.Mesh(new THREE.SphereGeometry(0.005, 10, 6), oro); s.position.copy(aT(q[0], q[1], q[2])); s.renderOrder = 8; stiraG.add(s)
    const c = new THREE.Mesh(new THREE.RingGeometry(r * 0.96, r, 40), new THREE.MeshBasicMaterial({ color: '#d6a64a', transparent: true, opacity: 0.5, depthTest: false, side: THREE.DoubleSide }))
    c.position.copy(s.position); c.lookAt(aT(q[0] + q[3], q[1] + q[4], q[2] + q[5])); c.renderOrder = 8; stiraG.add(c)
  }
  const m = media(puntiStira, 0), n = media(puntiStira, 3), l = Math.hypot(...n) || 1
  manigliaStira = new THREE.Mesh(new THREE.SphereGeometry(0.014, 14, 10), new THREE.MeshBasicMaterial({ color: '#f0c062', depthTest: false }))
  manigliaStira.position.copy(aT(...m.map((x, i) => x + n[i] / l * 0.05) as V3)); manigliaStira.renderOrder = 9; stiraG.add(manigliaStira)
  const linea = new THREE.Line(new THREE.BufferGeometry().setFromPoints([aT(...m), manigliaStira.position.clone()]), new THREE.LineBasicMaterial({ color: '#d6a64a', depthTest: false })); linea.renderOrder = 9; stiraG.add(linea)
}
/** Lo stiramento: una maniglia sulla zona dei punti; a gesto finito le passate d'amalgama lungo il tratto stirato. */
function stiramento (v: V3, finito: boolean): Tratto {
  const S2 = I('stira'), r = S2.raggio / 100, z = puntiStira.map((q) => fisso(q.slice(0, 3))), simm = S2.simm && z.some((q) => Math.abs(q[0]) > 0.01)
  const out = conSpecchio({ t: 'maniglia', p: z[0], r, sf: 1, f: 1, v: fisso(v), zona: z }, simm, [1, 0, 0])
  if (finito && S2.giri > 0) {
    const passi = Math.max(2, Math.ceil(Math.hypot(...v) / (r * 0.5)))
    for (let g = 0; g < S2.giri; g++) for (const q of z) for (let k = 0; k <= passi; k++) out.push(...conSpecchio({ t: 'amalgama', p: fisso(q.map((x, i) => x + v[i] * k / passi)), r: r * 1.2, f: S2.forza, pr: 'morbido' }, simm, [1, 0, 0]))
  }
  return out
}

// ---------- una pennellata dei pennelli, dal punto del mouse
function dab (tr: Tratto, p: V3, n: V3, da?: V3) {
  const v = I(), t = S.attrezzo as Pennellata['t'], d: Pennellata = { t, p: fisso(p), r: v.raggio / 100, f: v.forza, n: fisso(n, 3) }
  if (t === 'strato') { d.s = v.spessore; if (!tr.length) d.inizio = true }
  if (t === 'taglio') { const pr = tr[0] ?? d; d.p = pr.p; d.n = pr.n; d.prof = v.prof } // il piano resta quello del primo punto
  if (t === 'maschera') d.modo = v.modo
  if (t === 'stendi') { if (!da) return; const m = p.map((x, i) => x - da[i]), l = Math.hypot(...m); if (!l) return; d.dir = fisso(m.map((x) => x / l), 3); d.passo = +l.toFixed(4) }
  if (v.profilo) d.pr = v.profilo
  if (t === 'argilla') d.s = v.spessore
  if (t === 'spigolo') d.pz = v.pizzico / 100
  if (t === 'solco') d.l = v.larghezza / 100
  const giri = t === 'liscia' || t === 'amalgama' ? v.giri : 1, nuove: Pennellata[] = []
  for (let g = 0; g < giri; g++) nuove.push(...conSpecchio(g ? { ...d, inizio: false } : d, v.simm, p))
  aggiungiSu(tr, nuove)
}

/** Sui modelli del tavolo la puntina porta il codice e il nome del modello (non ci sono masse). */
const nomeModello = (c: string) => { const m = modelliTavolo().find((x) => x.codice === c); return m ? `${c} ${m.nome}` : c }

el.addEventListener('pointerdown', (e) => {
  if (e.button !== 0) return
  const prendi = (g: Gesto) => { gesto = g; ctr.enabled = false; el.setPointerCapture(e.pointerId) }
  if (S.attrezzo === 'scegli' && maniglie.children.length) { const h = colpo(e, maniglie.children); if (h) return prendi({ tipo: 'maniglia-massa', o: h.object, piano: pianoVista(h.object.position.clone()), da: h.object.position.clone() }) }
  if (S.attrezzo === 'zona' && frecciaZona) { const h = colpo(e, [frecciaZona]); if (h) { iniziaSu(); return prendi({ tipo: 'estrudi', da: h.point.clone(), sposta: 0 }) } }
  if (S.attrezzo === 'stira' && manigliaStira) { const h = colpo(e, [manigliaStira]); if (h) { iniziaSu(); return prendi({ tipo: 'stira', base: manigliaStira.position.clone(), piano: pianoVista(manigliaStira.position.clone()), v: [0, 0, 0] }) } }
  let h = colpo(e), sulModello: string | undefined
  // i pennelli, l'estrusore e «Stira» lavorano anche sui modelli importati del tavolo, direttamente (Nico 21/12)
  const scolpisce = PENNELLI.includes(S.attrezzo) || S.attrezzo === 'zona' || S.attrezzo === 'stira'
  if (scolpisce) {
    const a = colpo(e, oggettiTavolo(), true) ?? (h ? undefined : colpoVicino(e)), g = a ? modelloDi(a.object) : null
    if (a && g && (!h || a.distance < h.distance)) {
      if (S.attrezzo === 'proboscide') { avvisa('La proboscide lavora solo sull\'argilla: per un modello importato premi «Scolpisci» accanto al suo nome.'); return prendi({ tipo: 'nulla' }) }
      const l = lavoroDi(g)
      if (typeof l === 'string') { avvisa(`Questo modello non si scolpisce direttamente: ${l}.`, true); return prendi({ tipo: 'nulla' }) }
      if ((S.attrezzo === 'zona' || S.attrezzo === 'stira') && modello !== l && (zona.length || puntiStira.length)) pulisciZone()
      modello = l; h = a
    } else if (h) {
      if ((S.attrezzo === 'zona' || S.attrezzo === 'stira') && modello && (zona.length || puntiStira.length)) pulisciZone()
      modello = null
    }
  }
  if (S.attrezzo === 'punto' || S.attrezzo === 'freccia') {
    const a = colpo(e, oggettiTavolo(), true); if (a && (!h || a.distance < h.distance)) { h = a; sulModello = modelloDi(a.object)?.name }
  }
  if (!h) {
    // con un pennello in mano la vista gira solo nel vuoto: sopra un modello (anche nella fessura fra due muscoli) no
    const sotto = scolpisce ? sopraUnModello(e) : undefined
    if (sotto) {
      // nella fessura fra due pezzi: il pennello parte appena il mouse tocca la superficie
      const l = lavoroDi(sotto)
      if (typeof l !== 'string' && PENNELLI.includes(S.attrezzo) && S.attrezzo !== 'tira' && S.attrezzo !== 'proboscide') {
        modello = l; iniziaGesto(l); return prendi({ tipo: 'pennello', tr: [], ultimo: [NaN, NaN, NaN] })
      }
      return prendi({ tipo: 'nulla' })
    }
    gesto = { tipo: 'gira' }; return
  }
  const p = daT(h.point), n = modello && h.object !== busto ? normaleDi(h) : normaleDati(h)
  if (S.attrezzo === 'scegli') { gesto = { tipo: 'clic', x: e.clientX, y: e.clientY, p }; return }
  if (S.attrezzo === 'sezione' || S.attrezzo === 'riferimento') { gesto = { tipo: 'nulla' }; return }
  if (S.attrezzo === 'righello') { gesto = { tipo: 'misura', x: e.clientX, y: e.clientY, p }; return }
  if (S.attrezzo === 'stira') { gesto = { tipo: 'stira-punto', x: e.clientX, y: e.clientY, p, n }; return }
  const vicine = () => sulModello ? [nomeModello(sulModello)] : masseVicine(S.ric.masse, p, 0.008, S.ric.simmetrica !== false)
  if (S.attrezzo === 'punto') { S.allegato = { punto: fisso(p), normale: fisso(n, 3), masse: vicine() }; mostraAllegato(); disegnaSegni(); $('#testo').focus(); return }
  if (S.attrezzo === 'freccia') return prendi({ tipo: 'freccia', a: fisso(p), an: fisso(n, 3), masse: sulModello ? vicine() : undefined })
  if (S.attrezzo === 'zona') { if (!zona.length) zonaG.clear(); aggiungiZona(p, n); return prendi({ tipo: 'zona' }) }
  if (!PENNELLI.includes(S.attrezzo)) return
  const tr: Tratto = []
  if (S.attrezzo === 'tira' || S.attrezzo === 'proboscide') {
    const r = I().raggio / 100, p0 = S.attrezzo === 'proboscide' ? fisso(p.map((v, i) => v - n[i] * r * 0.5)) : fisso(p)
    iniziaSu(); return prendi({ tipo: S.attrezzo, tr, p: p0, piano: pianoVista(h.point.clone()), da: h.point.clone() })
  }
  if (modello) iniziaGesto(modello); else { S.tratti.push(tr); segnaModifica(); segnaUltimo('scultura') }
  prendi({ tipo: 'pennello', tr, ultimo: p }); dab(tr, p, n)
})

/** Un colpo poco attorno al mouse (fino a 18 pixel): i modelli a pezzi hanno fessure fra un muscolo e l'altro. */
function colpoVicino (e: PointerEvent) {
  for (const r of [5, 10, 18]) for (let k = 0; k < 8; k++) {
    const a = colpo({ clientX: e.clientX + r * Math.cos(k * Math.PI / 4), clientY: e.clientY + r * Math.sin(k * Math.PI / 4) } as PointerEvent, oggettiTavolo(), true)
    if (a && modelloDi(a.object)) return a
  }
  return undefined
}
/** Il modello del tavolo nella cui sagoma a schermo (scatola) sta il mouse. */
function sopraUnModello (e: PointerEvent) {
  const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 2 - 1, y = -(e.clientY - r.top) / r.height * 2 + 1
  return (oggettiTavolo()[0].children as THREE.Group[]).find((g) => {
    if (!g.visible) return false
    const b = new THREE.Box3().setFromObject(g); if (b.isEmpty()) return false
    const s = new THREE.Box3()
    for (let i = 0; i < 8; i++) s.expandByPoint(new THREE.Vector3(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(cam))
    return x >= s.min.x && x <= s.max.x && y >= s.min.y && y <= s.max.y
  })
}

/** Il cursore d'oro sulla scultura, grigio dove il pennello non lavora. */
function tinta (attivo: boolean) { (cursore.material as THREE.MeshBasicMaterial).color.set(attivo ? '#d6a64a' : '#8a8f99'); if (attivo) suggerisci('') }
let ultimoSugg = ''
function suggerisci (t: string) { if (t === ultimoSugg) return; ultimoSugg = t; const s = $('#suggerimento'); s.textContent = t; s.hidden = !t }

el.addEventListener('pointermove', (e) => {
  const g = gesto, h = !g ? colpo(e) : g.tipo === 'pennello' || g.tipo === 'zona' ? colpoSu(e) : g.tipo === 'freccia' ? (colpo(e) ?? colpo(e, oggettiTavolo(), true)) : undefined
  if ((PENNELLI.includes(S.attrezzo) || S.attrezzo === 'zona') && h) {
    const r = I().raggio / 100 * (S.attrezzo === 'zona' ? 0.55 : 1); cursore.visible = true; cursore.position.copy(h.point); cursore.scale.setScalar(r); cursore.lookAt(h.point.clone().add(h.face!.normal))
    tinta(true)
  } else if ((PENNELLI.includes(S.attrezzo) || S.attrezzo === 'zona') && !g) {
    // fuori dalla scultura il pennello si vede lo stesso (regola di Nico 21/12): grigio, sul modello che non si scolpisce
    // o nel vuoto alla distanza del centro della vista
    const r = I().raggio / 100 * (S.attrezzo === 'zona' ? 0.55 : 1), a = colpo(e, oggettiTavolo(), true)
    const p = a ? a.point : suPiano(e, pianoVista(ctr.target.clone()))
    const suModello = !!(a && modelloDi(a.object))
    if (p) { cursore.visible = true; cursore.position.copy(p); cursore.scale.setScalar(r); cursore.lookAt(a?.face ? p.clone().add(a.face.normal.clone().transformDirection(a.object.matrixWorld)) : cam.position); tinta(suModello) } else cursore.visible = false
    if (!suModello) suggerisci(a ? 'Questo pezzo non si scolpisce: premi «Scolpisci» accanto al suo nome per farne argilla.' : '')
  } else cursore.visible = false
  if (!g) return
  if (g.tipo === 'pennello' && h) {
    const p = daT(h.point), r = I().raggio / 100, d = Math.hypot(p[0] - g.ultimo[0], p[1] - g.ultimo[1], p[2] - g.ultimo[2])
    if (!Number.isFinite(g.ultimo[0]) || d > r * 0.3) { const da = Number.isFinite(g.ultimo[0]) ? g.ultimo : undefined; g.ultimo = p; dab(g.tr, p, modello ? normaleDi(h) : normaleDati(h), da) }
  } else if (g.tipo === 'zona' && h) aggiungiZona(daT(h.point), modello ? normaleDi(h) : normaleDati(h))
  else if (g.tipo === 'tira' || g.tipo === 'proboscide') {
    const q = suPiano(e, g.piano); if (!q) return; const v = I()
    const d: Pennellata = g.tipo === 'tira' ? { t: 'tira', p: g.p, r: v.raggio / 100, f: 1, v: fisso(daT(q.clone().sub(g.da))), pr: v.profilo } : { t: 'proboscide', p: g.p, q: fisso(daT(q)), r: v.raggio / 100, rp: v.punta / 100, k: v.raccordo / 100, f: 1 }
    g.tr.length = 0; g.tr.push(...conSpecchio(d, v.simm, g.p)); anteprimaSu(g.tr)
  } else if (g.tipo === 'estrudi') {
    const n = frecciaZona!.userData.n as V3, dir = aT(...n).normalize(), vista = cam.getWorldDirection(new THREE.Vector3())
    const q = suPiano(e, new THREE.Plane().setFromNormalAndCoplanarPoint(new THREE.Vector3().crossVectors(dir, new THREE.Vector3().crossVectors(dir, vista)).normalize(), g.da)); if (!q) return
    const cmax = I('zona').corsa / 100, t = Math.max(-cmax, Math.min(cmax, q.clone().sub(g.da).dot(dir)))
    g.sposta = t; frecciaZona!.position.copy(frecciaZona!.userData.base).addScaledVector(dir, t); anteprimaSu(estrusione(t), I('zona').simm)
  } else if (g.tipo === 'stira') {
    const q = suPiano(e, g.piano); if (!q) return
    let v = daT(q.clone().sub(g.base)); const l = Math.hypot(...v), cmax = I('stira').corsa / 100; if (l > cmax) v = v.map((x) => x * cmax / l) as V3
    g.v = v; manigliaStira!.position.copy(g.base).add(aT(...v)); anteprimaSu(stiramento(v, false), I('stira').simm)
  } else if (g.tipo === 'maniglia-massa') {
    const q = suPiano(e, g.piano); if (!q) return
    const m = trova(S.scelta!)!, d = daT(q.clone().sub(g.da)); if (g.o.userData.lato < 0) d[0] *= -1
    g.da = q; muoviManiglia(m, g.o.userData.nome, d); g.o.position.copy(q); segnaModifica(); void ricalcola()
  } else if (g.tipo === 'freccia' && h) { g.b = fisso(daT(h.point)); disegnaSegni({ a: g.a, b: g.b }) }
})

function fine (e: PointerEvent) {
  const g = gesto; if (!g) return; gesto = null; ctr.enabled = true
  const fermo = 'x' in g && Math.hypot(e.clientX - g.x, e.clientY - g.y) < 5
  if (g.tipo === 'clic' && fermo) { const ids = masseVicine(S.ric.masse, g.p, 0.006, S.ric.simmetrica !== false); scegli(ids[0] ?? null) }
  if (g.tipo === 'freccia' && g.b) { S.allegato = { freccia: [g.a, g.b], normale: g.an, masse: g.masse ?? masseVicine(S.ric.masse, g.a, 0.008, S.ric.simmetrica !== false) }; mostraAllegato(); disegnaSegni(); $('#testo').focus() }
  if (g.tipo === 'zona' && zona.length) piazzaFreccia()
  if (g.tipo === 'estrudi') {
    if (Math.abs(g.sposta) > 0.0005) { const tr = estrusione(g.sposta), n = frecciaZona!.userData.n as V3; confermaSu(tr, I('zona').simm); frecciaZona!.userData.base = frecciaZona!.position.clone(); zona = zona.map((q) => q.map((v, i) => (i < 3 ? v + n[i] * g.sposta : v))) } else confermaSu([], I('zona').simm)
  }
  if (g.tipo === 'stira') {
    if (Math.hypot(...g.v) > 0.0005) { confermaSu(stiramento(g.v, true), I('stira').simm); puntiStira = puntiStira.map((q) => q.map((x, i) => (i < 3 ? x + g.v[i] : x))); disegnaStira() } else confermaSu([], I('stira').simm)
  }
  if (g.tipo === 'stira-punto' && fermo) { puntiStira.push([...g.p, ...g.n]); disegnaStira() }
  if (g.tipo === 'misura' && fermo) {
    if (!righello.a) { righello.a = g.p; avvisa('Primo punto preso: clicca il secondo.') } else { righello.misure.push([righello.a, g.p]); righello.a = null; elencaMisure() }
    disegnaMisure()
  }
  if (g.tipo === 'tira' || g.tipo === 'proboscide') confermaSu(g.tr)
  if (g.tipo === 'pennello') { if (modello) fineGesto(); else if (!g.tr.length) S.tratti.splice(S.tratti.indexOf(g.tr), 1) }
}
el.addEventListener('pointerup', fine); el.addEventListener('pointercancel', fine)
el.addEventListener('pointerleave', () => { cursore.visible = false; suggerisci('') })
el.addEventListener('dblclick', () => { if (S.attrezzo === 'zona' || S.attrezzo === 'stira') pulisciZone() })
