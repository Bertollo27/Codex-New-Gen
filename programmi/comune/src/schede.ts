// LE SCHEDE DEI BANCHI (Nico 21/12: «niente finestre separate», poi «porta l'impostazione browser in tutti i banchi»).
// Un'unica finestra per programma e dentro le cose aperte (tavoli, modelli, animazioni…) come le schede di un browser.
// Ogni scheda è la pagina del programma (una WebContentsView a sé, con la sua scena); in cima la striscia delle schede,
// una piccola pagina della base comune (pagina/striscia/). Solo la scheda davanti si vede e si disegna.
// Nato nel banco di scultura (PR 288), qui generico: la chiave di una scheda la sceglie il programma. Electron arriva
// come parametro (la base comune non importa Electron), come in avvioConAggiornamento.
import { primaDiChiudere, type PaginaDaChiudere } from './chiusura.ts'

export const ALTEZZA_STRISCIA = 38

/* eslint-disable @typescript-eslint/no-explicit-any */
/** La pagina di una scheda, per quel che serve qui (è una WebContents di Electron). */
export interface PaginaScheda {
  on (evento: string, f: (...a: any[]) => void): unknown
  close (o?: { waitForBeforeUnload: boolean }): void
  focus (): void
  loadFile (f: string, o?: { query?: Record<string, string> }): Promise<void>
  loadURL (u: string): Promise<void>
}
interface Vista { webContents: PaginaScheda; setBackgroundColor (c: string): void; setVisible (v: boolean): void; setBounds (r: { x: number; y: number; width: number; height: number }): void }
interface Finestra {
  webContents: { send (canale: string, ...a: unknown[]): void }
  contentView: { addChildView (v: any): void; removeChildView (v: any): void }
  removeMenu (): void; on (e: string, f: (...a: any[]) => void): unknown; loadFile (f: string, o?: { query?: Record<string, string> }): Promise<void>
  isDestroyed (): boolean; close (): void; setTitle (t: string): void; getContentSize (): number[]
}
/** Ciò che serve di Electron: il programma passa `{ BrowserWindow, WebContentsView, dialog, ipcMain }`. */
export interface PezziSchede {
  BrowserWindow: new (o: any) => any
  WebContentsView: new (o: any) => any
  dialog: { showMessageBoxSync (w: any, o: any): number }
  ipcMain: { handle (canale: string, f: (e: unknown, ...a: unknown[]) => unknown): void }
}

export interface OpzioniSchede {
  /** il nome del programma, in cima alla finestra: «<titolo> · <nome della scheda>» */
  titolo: string
  /** il colore del banco (COLORI_BANCHI): la riga sopra la scheda davanti */
  colore: string
  icona: string
  preloadPagina: string
  /** il ponte della striscia: un file del programma che chiama esponiStriscia (schede-ponte.ts) */
  preloadStriscia: string
  /** la pagina del programma: un file (index.html) o un indirizzo (es. banco://app/pagina/index.html) */
  pagina: string
  /** schede/schede.html costruito da costruisciStriscia */
  striscia: string
  /** il parametro con cui la pagina riceve la chiave (?tavolo=…, ?scheda=…); di norma «scheda» */
  parametro?: string
  /** altri parametri della pagina di una scheda (es. il modello da aprire) */
  query?: (chiave: string) => Record<string, string | undefined>
  /** come si chiama la scheda (il nome del tavolo, del modello…) */
  nome: (chiave: string) => string
  /** il codice piccolo accanto al nome (di norma la chiave; '' = niente) */
  codice?: (chiave: string) => string
  /** righe del suggerimento sulla scheda (es. i modelli sul tavolo) */
  dettagli?: (chiave: string) => string[]
  /** ricorda le schede aperte per il prossimo avvio */
  ricorda?: (aperte: string[], davanti: string) => void
  /** + o Ctrl+T: la chiave di una scheda nuova */
  nuova: () => string
  /** doppio clic sul nome; senza, il nome non si cambia dalla striscia */
  rinomina?: (chiave: string, nome: string) => void
  /** chiusa una scheda (dopo che la pagina si è chiusa) */
  chiusa?: (chiave: string) => void
  /** ultima scheda chiusa = si chiude il programma */
  allaChiusura: () => void
  larghezza?: number
  altezza?: number
}

export interface StatoStriscia { schede: { chiave: string; nome: string; codice: string; dettagli: string[] }[]; davanti: string; rinomina: boolean }

export class Schede<WC = PaginaScheda> {
  readonly w: Finestra
  private viste = new Map<string, Vista>()
  private ordine: string[] = []
  private davanti = ''
  /** si chiude tutta la finestra: le schede che spariscono non si «dimenticano» (al riavvio si riaprono) */
  private chiudendo = false
  /** la chiusura della finestra ha già passato il conto del lavoro non salvato */
  private permessa = false
  private chiedendo = false
  /** schede la cui chiusura è già stata confermata: la loro beforeunload non chiede di nuovo */
  private lasciate = new Set<string>()
  private pronta: Promise<void>
  private o: OpzioniSchede
  private e: PezziSchede

  constructor (e: PezziSchede, o: OpzioniSchede) {
    this.e = e; this.o = o
    this.w = new e.BrowserWindow({
      width: o.larghezza ?? 1500, height: o.altezza ?? 960, backgroundColor: '#15171c', icon: o.icona, title: o.titolo,
      webPreferences: { preload: o.preloadStriscia, contextIsolation: true, sandbox: true, nodeIntegration: false },
    }) as Finestra
    this.w.removeMenu()
    this.w.on('page-title-updated', (ev: { preventDefault (): void }) => ev.preventDefault())
    for (const ev of ['resize', 'show', 'ready-to-show', 'maximize', 'unmaximize', 'restore']) this.w.on(ev, () => this.disponi())
    // chiusa la finestra: prima il conto degli elementi non salvati in tutte le schede (chiusura.ts)
    this.w.on('close', (ev?: { preventDefault (): void }) => {
      if (!this.permessa) { ev?.preventDefault(); void this.chiediEChiudi(); return }
      this.chiudendo = true
    })
    this.w.on('closed', () => o.allaChiusura())
    this.pronta = this.w.loadFile(o.striscia, { query: { colore: o.colore } })
    const h = e.ipcMain.handle.bind(e.ipcMain)
    h('schede:attiva', (_e, t) => { if (typeof t === 'string' && this.viste.has(t)) this.attiva(t) })
    h('schede:chiudi', (_e, t) => { if (typeof t === 'string') void this.chiudi(t) })
    h('schede:nuova', () => { void this.apri(o.nuova()) })
    h('schede:rinomina', (_e, t, n) => { if (o.rinomina && typeof t === 'string' && this.viste.has(t) && typeof n === 'string') { o.rinomina(t, n.slice(0, 60)); this.aggiorna() } })
    h('schede:sposta', (_e, t, verso) => this.sposta(String(t), verso === 1 ? 1 : -1))
    // la striscia chiede lo stato appena è pronta (le schede aperte prima del suo caricamento non si perdono)
    h('schede:stato', () => this.stato())
  }

  /** Apre la chiave in una scheda (o porta davanti quella che c'è già). */
  async apri (chiave: string, davanti = true): Promise<WC> {
    await this.pronta
    const c = this.viste.get(chiave)
    if (c) { if (davanti) this.attiva(chiave); return c.webContents as WC }
    const v = new this.e.WebContentsView({ webPreferences: { preload: this.o.preloadPagina, contextIsolation: true, sandbox: true, nodeIntegration: false } }) as Vista
    v.setBackgroundColor('#15171c')
    this.viste.set(chiave, v); this.ordine.push(chiave)
    this.w.contentView.addChildView(v)
    v.setVisible(false); this.disponi()
    const wc = v.webContents
    wc.on('before-input-event', (ev: { preventDefault (): void }, i: Tasto & { type: string }) => { if (i.type === 'keyDown' && this.tasto(i)) ev.preventDefault() })
    // una scheda con lavoro non salvato chiede prima di chiudersi (la pagina lo dice con beforeunload)
    wc.on('will-prevent-unload', (ev: { preventDefault (): void }) => {
      if (this.lasciate.has(chiave)) { ev.preventDefault(); return }
      const r = this.e.dialog.showMessageBoxSync(this.w, { type: 'question', buttons: ['Chiudi comunque', 'Annulla'], defaultId: 1, cancelId: 1, title: 'Lavoro non salvato', message: `Su «${this.o.nome(chiave)}» c'è lavoro non salvato. Chiudo la scheda lo stesso?` })
      if (r === 0) ev.preventDefault()
    })
    wc.on('destroyed', () => this.togli(chiave))
    // la misura della finestra può arrivare dopo (Windows e Xvfb): si rimisura anche a pagina caricata
    wc.on('did-finish-load', () => this.disponi())
    this.aggiorna()
    if (davanti || !this.davanti) this.attiva(chiave)
    const query: Record<string, string> = {}
    for (const [k, v] of Object.entries(this.o.query?.(chiave) ?? {})) if (v !== undefined) query[k] = v
    query[this.o.parametro ?? 'scheda'] = chiave
    if (/^[a-z][\w+.-]*:\/\//i.test(this.o.pagina)) await wc.loadURL(this.o.pagina + '?' + new URLSearchParams(query).toString())
    else await wc.loadFile(this.o.pagina, { query })
    return wc as WC
  }

  /** Porta davanti una scheda: solo lei si vede (e si disegna). */
  attiva (chiave: string) {
    if (!this.viste.has(chiave)) return
    this.davanti = chiave
    for (const [t, v] of this.viste) v.setVisible(t === chiave)
    this.disponi()
    this.viste.get(chiave)!.webContents.focus()
    this.aggiorna()
  }

  /** Chiude una scheda: se ha elementi non salvati prima il conto (Salva tutti, Continua senza salvare, Annulla). */
  async chiudi (chiave: string) {
    const v = this.viste.get(chiave); if (!v || this.chiedendo) return
    this.chiedendo = true
    try {
      if (!(await primaDiChiudere(this.e.dialog, this.w, [this.daChiudere(chiave, v)]))) return
      this.lasciate.add(chiave)
      v.webContents.close({ waitForBeforeUnload: true })
    } finally { this.chiedendo = false }
  }

  private daChiudere (chiave: string, v: Vista): PaginaDaChiudere {
    const wc = v.webContents as unknown as Partial<PaginaDaChiudere>
    return { nome: this.o.nome(chiave), executeJavaScript: (js, g) => wc.executeJavaScript ? wc.executeJavaScript(js, g) : Promise.resolve(null) }
  }

  private async chiediEChiudi () {
    if (this.chiedendo) return
    this.chiedendo = true
    let si = false
    try { si = await primaDiChiudere(this.e.dialog, this.w, this.ordine.map((k) => this.daChiudere(k, this.viste.get(k)!))) } finally { this.chiedendo = false }
    if (!si || this.w.isDestroyed()) return
    this.permessa = true; this.w.close()
  }

  private togli (chiave: string) {
    const v = this.viste.get(chiave); if (!v) return
    const i = this.ordine.indexOf(chiave)
    this.viste.delete(chiave); this.ordine.splice(i, 1)
    if (this.chiudendo || this.w.isDestroyed()) return
    this.w.contentView.removeChildView(v)
    try { this.o.chiusa?.(chiave) } catch { /* non ferma le schede */ }
    if (!this.ordine.length) { this.w.close(); return }
    if (this.davanti === chiave) this.attiva(this.ordine[Math.min(i, this.ordine.length - 1)]); else this.aggiorna()
  }

  private sposta (chiave: string, verso: 1 | -1) {
    const i = this.ordine.indexOf(chiave), j = i + verso
    if (i < 0 || j < 0 || j >= this.ordine.length) return
    ;[this.ordine[i], this.ordine[j]] = [this.ordine[j], this.ordine[i]]; this.aggiorna()
  }

  /** La pagina di una scheda, se è aperta. */
  di (chiave: string): WC | undefined { return this.viste.get(chiave)?.webContents as WC | undefined }
  tutte (): WC[] { return [...this.viste.values()].map((v) => v.webContents as WC) }
  aperte (): string[] { return [...this.ordine] }
  get chiaveDavanti (): string { return this.davanti }

  stato (): StatoStriscia {
    return { schede: this.ordine.map((t) => ({ chiave: t, nome: this.o.nome(t), codice: this.o.codice ? this.o.codice(t) : t, dettagli: this.o.dettagli?.(t) ?? [] })), davanti: this.davanti, rinomina: !!this.o.rinomina }
  }

  /** Ridisegna la striscia (nomi, ordine, quale è davanti), aggiorna il titolo e ricorda le schede aperte. */
  aggiorna () {
    if (this.w.isDestroyed()) return
    this.w.webContents.send('schede:stato', this.stato())
    if (!this.davanti) return
    this.w.setTitle(`${this.o.titolo} · ${this.o.nome(this.davanti)}`)
    try { this.o.ricorda?.(this.ordine, this.davanti) } catch { /* non ferma le schede */ }
  }

  private disponi () {
    if (this.w.isDestroyed()) return
    const [l, a] = this.w.getContentSize()
    for (const v of this.viste.values()) v.setBounds({ x: 0, y: ALTEZZA_STRISCIA, width: l, height: Math.max(0, a - ALTEZZA_STRISCIA) })
  }

  /** Tasti delle schede, come in un browser: Ctrl+Tab / Ctrl+Maiusc+Tab, Ctrl+1…9, Ctrl+T nuova, Ctrl+W chiude. */
  tasto (i: Tasto): boolean {
    if (!(i.control || i.meta) || i.alt) return false
    const k = i.key.toLowerCase(), n = this.ordine.length, p = this.ordine.indexOf(this.davanti)
    if (k === 'tab' && n > 1) { this.attiva(this.ordine[(p + (i.shift ? n - 1 : 1)) % n]); return true }
    if (/^[1-9]$/.test(k)) { const j = k === '9' ? n - 1 : Number(k) - 1; if (j < n) this.attiva(this.ordine[j]); return true }
    if (k === 't') { void this.apri(this.o.nuova()); return true }
    if (k === 'w') { if (this.davanti) void this.chiudi(this.davanti); return true }
    return false
  }
}

export interface Tasto { key: string; control: boolean; meta: boolean; shift: boolean; alt: boolean }
