// GLI STRATI DELLA FASE COLORE sopra la vista: la scelta (azzurra) e i punti simili (gialli) che «si illuminano sul
// vestito», le zone registrate coi loro colori, i margini, le zone nascoste, il cerchio del pennello, il confronto con la texture
// originale (asse + cerchio sul cursore, Nico 20/12 23:49) e la lente. Solo disegno: le scelte arrivano già fatte.
import * as THREE from 'three'
import type { Colpo, Vista3d } from './vista3d.ts'

const LUCE = (c: number, o: number) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })
const GIALLO = LUCE(0xffc83d, 0.85), AZZURRO = LUCE(0x3dd6ff, 0.8), ARANCIO = LUCE(0xff7a1a, 0.85)

export class StratiColore {
  private v: Vista3d
  private gruppo = new THREE.Group()
  private zoneG = new THREE.Group()
  private sceltaG = new THREE.Group()
  private famG = new THREE.Group()
  private margG = new THREE.Group()
  private matMargini = new THREE.MeshBasicMaterial({ color: 0xff2d78, transparent: true, opacity: 0.9, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 })
  private pos: THREE.BufferAttribute | null = null
  private nor: THREE.BufferAttribute | null = null
  private anelloM = new THREE.Mesh(new THREE.RingGeometry(0.96, 1, 48), new THREE.MeshBasicMaterial({ color: 0x3dd6ff, transparent: true, opacity: 0.9, depthTest: false, side: THREE.DoubleSide }))
  private indici: Map<THREE.BufferGeometry, ArrayLike<number>> = new Map()
  /** LA SCELTA AZZURRA VIVA (Nico 24/12: «è lento quando uso il tool»): un indice che cambia solo nei triangoli toccati
   * dalla passata (slot di ogni triangolo, -1 = fuori); si rifà da capo solo quando la scelta cambia tutta */
  private viva: { me: THREE.Mesh; ix: Uint32Array; slot: Int32Array; n: number; da: number; a: number } | null = null
  /** confronto con l'originale: asse (0-1 della larghezza), raggio del cerchio in px */
  confronto = { acceso: false, asse: 0.5, R: 90 }
  lente = { accesa: false, zoom: 3, D: 200 }
  private mouse: [number, number] | null = null
  private rt: THREE.WebGLRenderTarget | null = null
  private quad: { scena: THREE.Scene; cam: THREE.Camera; mat: THREE.ShaderMaterial } | null = null
  private asseEl: HTMLElement
  private lenteEl: { cv: HTMLCanvasElement; r: THREE.WebGLRenderer; cam: THREE.PerspectiveCamera } | null = null

  constructor (v: Vista3d, contenitore: HTMLElement) {
    this.v = v; this.anelloM.renderOrder = 1001; this.anelloM.visible = false
    this.gruppo.add(this.zoneG, this.famG, this.margG, this.sceltaG, this.anelloM); this.gruppo.visible = false; v.scena.add(this.gruppo)
    v.dopoDisegno = () => { if (this.gruppo.visible && this.confronto.acceso) this.disegnaConfronto(); if (this.gruppo.visible && this.lente.accesa) this.disegnaLente() }
    v.tela.addEventListener('pointermove', (e) => { const r = v.tela.getBoundingClientRect(); this.mouse = [e.clientX - r.left, e.clientY - r.top]; if (this.confronto.acceso || this.lente.accesa) v.segnaSporco() })
    v.tela.addEventListener('pointerleave', () => { this.mouse = null; this.anelloM.visible = false; if (this.lenteEl) this.lenteEl.cv.style.display = 'none'; v.segnaSporco() })
    // maniglia dell'asse: una striscia sottile sopra la vista, il resto resta libero per girare il modello
    const a = this.asseEl = document.createElement('div'); a.className = 'asse-confronto'; a.title = 'Trascina: a sinistra la texture originale, a destra la vista scelta'; a.hidden = true
    a.append(document.createElement('span')); contenitore.append(a)
    let tiro = false
    a.addEventListener('pointerdown', (e) => { e.preventDefault(); e.stopPropagation(); tiro = true; a.setPointerCapture(e.pointerId) })
    a.addEventListener('pointermove', (e) => { if (!tiro) return; const r = v.tela.getBoundingClientRect(); this.confronto.asse = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)); this.posaAsse(); v.segnaSporco() })
    a.addEventListener('pointerup', () => { tiro = false }); a.addEventListener('pointercancel', () => { tiro = false })
    new ResizeObserver(() => this.posaAsse()).observe(contenitore)
  }

  /** Nello spezzato dei pezzi le famiglie si nascondono (i margini restano, per la riga e «fino ai margini»). */
  set conEsploso (on: boolean) { this.famG.visible = !on; this.v.segnaSporco() }

  /** Accesi solo nella fase Colore. */
  set acceso (on: boolean) { this.gruppo.visible = on; this.asseEl.hidden = !(on && this.confronto.acceso); if (!on && this.lenteEl) this.lenteEl.cv.style.display = 'none'; this.v.segnaSporco() }

  /** Un modello nuovo: posizioni e normali di tutti i triangoli una volta sola, niente nascosto. */
  nuovoModello () {
    this.zoneG.clear(); this.sceltaG.clear(); this.famG.clear(); this.margG.clear(); this.indici.clear()
    if (this.viva) { this.viva.me.geometry.dispose(); this.gruppo.remove(this.viva.me); this.viva = null }
    const t = this.v.triangoli, n = new Float32Array(t.length), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3()
    for (let i = 0; i < t.length; i += 9) {
      a.fromArray(t, i); b.fromArray(t, i + 3); c.fromArray(t, i + 6); c.sub(b); b.sub(a); b.cross(c).normalize()
      for (let k = 0; k < 9; k += 3) { n[i + k] = b.x; n[i + k + 1] = b.y; n[i + k + 2] = b.z }
    }
    this.pos = new THREE.BufferAttribute(t, 3); this.nor = new THREE.BufferAttribute(n, 3)
  }

  private maglia (facce: Uint8Array, mat: THREE.Material): THREE.Mesh | null {
    let n = 0; for (let i = 0; i < facce.length; i++) n += facce[i]
    if (!n || !this.pos) return null
    const ix = new Uint32Array(n * 3); let o = 0
    for (let t = 0; t < facce.length; t++) if (facce[t]) { ix[o++] = t * 3; ix[o++] = t * 3 + 1; ix[o++] = t * 3 + 2 }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', this.pos); g.setAttribute('normal', this.nor!); g.setIndex(new THREE.BufferAttribute(ix, 1))
    const m = new THREE.Mesh(g, mat); m.raycast = () => {}; m.renderOrder = 990; return m
  }

  private svuota (g: THREE.Group) { for (const c of g.children) (c as THREE.Mesh).geometry?.dispose(); g.clear() }

  /** La scelta azzurra, i punti simili gialli e il «vicino» arancio del taglio nel solco (un byte per triangolo). */
  scelta (scelta: Uint8Array | null, corrente: Uint8Array | null, vicino: Uint8Array | null = null) {
    this.svuota(this.sceltaG)
    this.impostaViva(scelta)
    for (const [f, m] of [[corrente, GIALLO], [vicino, ARANCIO]] as const) { const x = f && this.maglia(f, m); if (x) this.sceltaG.add(x) }
    this.v.segnaSporco()
  }

  /** La scelta azzurra da capo (un giro su tutti i triangoli). */
  private impostaViva (f: Uint8Array | null) {
    if (!this.pos) return
    const nt = this.pos.count / 3
    if (!this.viva || this.viva.slot.length !== nt) {
      if (this.viva) { this.viva.me.geometry.dispose(); this.gruppo.remove(this.viva.me) }
      const ix = new Uint32Array(nt * 3), g = new THREE.BufferGeometry(), a = new THREE.BufferAttribute(ix, 1); a.setUsage(THREE.DynamicDrawUsage)
      g.setAttribute('position', this.pos); g.setAttribute('normal', this.nor!); g.setIndex(a)
      const me = new THREE.Mesh(g, AZZURRO); me.raycast = () => {}; me.renderOrder = 990; me.frustumCulled = false
      this.gruppo.add(me); this.viva = { me, ix, slot: new Int32Array(nt), n: 0, da: Infinity, a: -1 }
    }
    const V = this.viva; V.slot.fill(-1); V.n = 0
    if (f) for (let t = 0; t < f.length; t++) if (f[t]) { V.slot[t] = V.n; V.ix[V.n * 3] = t * 3; V.ix[V.n * 3 + 1] = t * 3 + 1; V.ix[V.n * 3 + 2] = t * 3 + 2; V.n++ }
    const ia = V.me.geometry.index!; ia.clearUpdateRanges(); ia.addUpdateRange(0, V.n * 3); ia.needsUpdate = true
    V.me.geometry.setDrawRange(0, V.n * 3); V.me.visible = V.n > 0; V.da = Infinity; V.a = -1
  }

  /** Un triangolo entra (on) o esce dalla scelta azzurra: solo il suo posto nell'indice (l'ultimo prende il posto lasciato). */
  cambiaScelta (t: number, on: boolean) {
    const V = this.viva; if (!V) return
    if (on && V.slot[t] < 0) {
      const k = V.n++; V.slot[t] = k; V.ix[k * 3] = t * 3; V.ix[k * 3 + 1] = t * 3 + 1; V.ix[k * 3 + 2] = t * 3 + 2
      V.da = Math.min(V.da, k); V.a = Math.max(V.a, k)
    } else if (!on && V.slot[t] >= 0) {
      const k = V.slot[t], u = --V.n, tu = V.ix[u * 3] / 3
      if (k !== u) { V.ix[k * 3] = tu * 3; V.ix[k * 3 + 1] = tu * 3 + 1; V.ix[k * 3 + 2] = tu * 3 + 2; V.slot[tu] = k; V.da = Math.min(V.da, k); V.a = Math.max(V.a, k) }
      V.slot[t] = -1
    }
  }

  /** Dopo i cambi di una passata: si manda alla scheda video solo il tratto d'indice toccato, e si ridisegna. */
  fineCambi () {
    const V = this.viva; if (!V) return
    const ia = V.me.geometry.index!
    if (V.a >= V.da) { ia.clearUpdateRanges(); ia.addUpdateRange(V.da * 3, (V.a - V.da + 1) * 3); ia.needsUpdate = true }
    V.me.geometry.setDrawRange(0, V.n * 3); V.me.visible = V.n > 0; V.da = Infinity; V.a = -1
    this.v.segnaSporco()
  }

  /** Le zone registrate col loro colore; sulla texture velate. */
  zone (z: { facce: Uint8Array; colore: number }[], velate: boolean) {
    for (const c of this.zoneG.children) ((c as THREE.Mesh).material as THREE.Material).dispose()
    this.svuota(this.zoneG)
    for (const q of z) { const m = this.maglia(q.facce, new THREE.MeshLambertMaterial({ color: q.colore, transparent: velate, opacity: velate ? 0.55 : 1, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 })); if (m) this.zoneG.add(m) }
    this.v.segnaSporco()
  }

  /** Le famiglie dei pattern, una tinta piatta per famiglia (velata sopra la texture). */
  famiglie (f: { facce: Uint8Array; colore: number }[]) {
    for (const c of this.famG.children) ((c as THREE.Mesh).material as THREE.Material).dispose()
    this.svuota(this.famG)
    for (const q of f) { const m = this.maglia(q.facce, new THREE.MeshBasicMaterial({ color: q.colore, transparent: true, opacity: 0.75, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); if (m) { m.renderOrder = 985; this.famG.add(m) } }
    this.v.segnaSporco()
  }

  /** I margini (i triangoli che li toccano), in fucsia sopra il modello: il nero spariva sulle texture scure. null = spenti. */
  margini (facce: Uint8Array | null) {
    this.svuota(this.margG)
    const m = facce && this.maglia(facce, this.matMargini); if (m) { m.renderOrder = 980; this.margG.add(m) }
    this.v.segnaSporco()
  }

  /** Le zone nascoste spariscono dal modello: i loro triangoli diventano punti (la numerazione resta). */
  nascondi (facce: Uint8Array | null) {
    for (const { me, da } of this.v.maglie) {
      const ix = me.geometry.index!; if (!this.indici.has(me.geometry)) this.indici.set(me.geometry, ix.array.slice() as ArrayLike<number>)
      const vero = this.indici.get(me.geometry)!, A = ix.array as Uint32Array
      for (let t = 0; t < A.length / 3; t++) {
        const via = facce && facce[da + t]
        A[t * 3] = vero[t * 3]; A[t * 3 + 1] = via ? vero[t * 3] : vero[t * 3 + 1]; A[t * 3 + 2] = via ? vero[t * 3] : vero[t * 3 + 2]
      }
      ix.needsUpdate = true
    }
    this.v.segnaSporco()
  }

  /** Il cerchio del pennello (azzurro), della gomma (rosso) o del vicino (arancio) sotto il puntatore. */
  anello (c: Colpo | null, r: number, gomma: boolean, vicino = false) {
    this.anelloM.visible = !!c
    if (c) { this.anelloM.position.fromArray(c.punto); this.anelloM.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(...c.normale)); this.anelloM.scale.setScalar(r); (this.anelloM.material as THREE.MeshBasicMaterial).color.set(gomma ? 0xff5a5a : vicino ? 0xff7a1a : 0x3dd6ff) }
    this.v.segnaSporco()
  }

  accendiConfronto (on: boolean) { this.confronto.acceso = on; this.asseEl.hidden = !on; this.posaAsse(); this.v.segnaSporco() }
  accendiLente (on: boolean) { this.lente.accesa = on; if (!on && this.lenteEl) this.lenteEl.cv.style.display = 'none'; this.v.segnaSporco() }

  private posaAsse () {
    const r = this.v.tela.getBoundingClientRect(), p = this.asseEl.parentElement!.getBoundingClientRect()
    this.asseEl.style.left = `${r.left - p.left + this.confronto.asse * r.width}px`; this.asseEl.style.top = `${r.top - p.top}px`; this.asseEl.style.height = `${r.height}px`
  }

  // passata «originale» in una texture fuori schermo (solo il modello con la sua texture), poi un quadrato la stende
  // sopra dove serve: a sinistra dell'asse e nel cerchio sul cursore
  private disegnaConfronto () {
    const R = this.v.renderer, dim = R.getDrawingBufferSize(new THREE.Vector2()), pr = R.getPixelRatio()
    if (!this.rt || this.rt.width !== dim.x || this.rt.height !== dim.y) { this.rt?.dispose(); this.rt = new THREE.WebGLRenderTarget(dim.x, dim.y, { type: THREE.HalfFloatType, samples: 4 }) }
    if (!this.quad) {
      const mat = new THREE.ShaderMaterial({
        uniforms: { t: { value: null }, asse: { value: 0 }, centro: { value: new THREE.Vector2(-1e4, -1e4) }, R: { value: 0 }, pr: { value: 1 } }, depthTest: false, depthWrite: false, transparent: true,
        vertexShader: 'varying vec2 vUv; void main () { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
        fragmentShader: `uniform sampler2D t; uniform float asse, R, pr; uniform vec2 centro; varying vec2 vUv;
          void main () { vec2 p = gl_FragCoord.xy; float d = distance(p, centro);
            if (abs(p.x - asse) < pr) { gl_FragColor = vec4(1.0, 0.18, 0.47, 1.0); return; }
            if (abs(d - R) < pr) { gl_FragColor = vec4(0.24, 0.84, 1.0, 1.0); return; }
            if (p.x > asse && d > R) discard;
            gl_FragColor = texture2D(t, vUv);
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
          }`,
      })
      const scena = new THREE.Scene(); scena.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat)); this.quad = { scena, cam: new THREE.Camera(), mat }
    }
    this.gruppo.visible = false; this.v.materiali('texture')
    R.setRenderTarget(this.rt); R.render(this.v.scena, this.v.camera); R.setRenderTarget(null)
    this.v.materiali(this.v.modoVista); this.gruppo.visible = true
    const u = this.quad.mat.uniforms, M = this.mouse
    u.t.value = this.rt.texture; u.asse.value = this.confronto.asse * dim.x; u.R.value = this.confronto.R * pr; u.pr.value = pr
    u.centro.value.set(M ? M[0] * pr : -1e4, M ? dim.y - M[1] * pr : -1e4)
    R.autoClear = false; R.render(this.quad.scena, this.quad.cam); R.autoClear = true
  }

  private disegnaLente () {
    const M = this.mouse; if (!M) return
    if (!this.lenteEl) {
      const cv = document.createElement('canvas'); cv.className = 'lente'; this.v.tela.parentElement!.append(cv)
      const r = new THREE.WebGLRenderer({ canvas: cv, antialias: true }); r.setPixelRatio(Math.min(2, devicePixelRatio || 1)); this.lenteEl = { cv, r, cam: new THREE.PerspectiveCamera() }
    }
    const { cv, r, cam } = this.lenteEl, D = this.lente.D, z = this.lente.zoom, W = this.v.tela.clientWidth, H = this.v.tela.clientHeight
    if (cv.width !== D * r.getPixelRatio()) { r.setSize(D, D, false); cv.style.width = cv.style.height = `${D}px` }
    cv.style.display = 'block'; cv.style.left = `${M[0] + 24}px`; cv.style.top = `${Math.max(0, M[1] - D - 24)}px`
    cam.copy(this.v.camera); cam.setViewOffset(W, H, M[0] - D / (2 * z), M[1] - D / (2 * z), D / z, D / z); cam.updateProjectionMatrix()
    r.render(this.v.scena, cam)
  }
}
