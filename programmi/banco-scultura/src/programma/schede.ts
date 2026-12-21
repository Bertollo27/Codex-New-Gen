// LE SCHEDE DEL BANCO (Nico 21/12): un'unica finestra, e dentro i tavoli come le schede aperte di un browser. Ogni
// scheda è la pagina del banco col suo tavolo (una WebContentsView, la sua scena 3D); in cima la striscia delle
// schede, una piccola pagina a sé. Solo la scheda davanti si disegna: le altre restano pronte ma ferme.
import { BrowserWindow, WebContentsView, dialog, ipcMain, type WebContents } from 'electron'

export const ALTEZZA_STRISCIA = 38

export interface Opzioni {
  icona: string
  preloadPagina: string
  preloadStriscia: string
  pagina: string                       // index.html del banco
  striscia: string                     // schede.html
  nome: (tavolo: string) => string      // nome della scheda: il nome del tavolo o il suo codice
  modelli: (tavolo: string) => string[] // per il suggerimento sulla scheda
  ricorda: (aperti: string[], davanti: string) => void
  nuovo: () => string                  // un tavolo nuovo e vuoto
  rinomina: (tavolo: string, nome: string) => void
  allaChiusura: () => void             // ultima scheda chiusa = si chiude il banco
}

export class Schede {
  readonly w: BrowserWindow
  private viste = new Map<string, WebContentsView>()
  private ordine: string[] = []
  private davanti = ''
  private pronta: Promise<void>

  private o: Opzioni

  constructor (o: Opzioni) {
    this.o = o
    this.w = new BrowserWindow({
      width: 1500, height: 960, backgroundColor: '#15171c', icon: o.icona, title: 'Banco di scultura',
      webPreferences: { preload: o.preloadStriscia, contextIsolation: true, sandbox: true, nodeIntegration: false },
    })
    this.w.removeMenu()
    this.w.on('page-title-updated', (e) => e.preventDefault())
    this.w.on('resize', () => this.disponi())
    this.w.on('closed', () => o.allaChiusura())
    this.pronta = this.w.loadFile(o.striscia)
    ipcMain.handle('schede:attiva', (_e, t: unknown) => { if (typeof t === 'string' && this.viste.has(t)) this.attiva(t) })
    ipcMain.handle('schede:chiudi', (_e, t: unknown) => { if (typeof t === 'string') this.chiudi(t) })
    ipcMain.handle('schede:nuova', () => { void this.apri(o.nuovo()) })
    ipcMain.handle('schede:rinomina', (_e, t: unknown, n: unknown) => { if (typeof t === 'string' && this.viste.has(t) && typeof n === 'string') { o.rinomina(t, n); this.aggiorna() } })
    ipcMain.handle('schede:sposta', (_e, t: unknown, verso: unknown) => {
      const i = this.ordine.indexOf(String(t)), j = i + (verso === 1 ? 1 : -1)
      if (i < 0 || j < 0 || j >= this.ordine.length) return
      ;[this.ordine[i], this.ordine[j]] = [this.ordine[j], this.ordine[i]]; this.aggiorna()
    })
  }

  /** Apre il tavolo in una scheda (o porta davanti quella che c'è già). */
  async apri (tavolo: string, davanti = true): Promise<WebContents> {
    await this.pronta
    const c = this.viste.get(tavolo)
    if (c) { if (davanti) this.attiva(tavolo); return c.webContents }
    const v = new WebContentsView({ webPreferences: { preload: this.o.preloadPagina, contextIsolation: true, sandbox: true, nodeIntegration: false } })
    v.setBackgroundColor('#15171c')
    this.viste.set(tavolo, v); this.ordine.push(tavolo)
    this.w.contentView.addChildView(v)
    v.setVisible(false)
    const wc = v.webContents
    wc.on('before-input-event', (e, i) => { if (i.type === 'keyDown' && this.tasto(i)) e.preventDefault() })
    // una scheda con lavoro non salvato chiede prima di chiudersi (la pagina lo dice con beforeunload)
    wc.on('will-prevent-unload', (e) => {
      const r = dialog.showMessageBoxSync(this.w, { type: 'question', buttons: ['Chiudi comunque', 'Annulla'], defaultId: 1, cancelId: 1, title: 'Lavoro non salvato', message: `Su «${this.o.nome(tavolo)}» c'è lavoro non salvato. Chiudo la scheda lo stesso?` })
      if (r === 0) e.preventDefault()
    })
    wc.on('destroyed', () => this.togli(tavolo))
    this.aggiorna()
    if (davanti || !this.davanti) this.attiva(tavolo)
    await wc.loadFile(this.o.pagina, { query: { tavolo } })
    return wc
  }

  /** Porta davanti una scheda: solo lei si vede (e si disegna). */
  attiva (tavolo: string) {
    if (!this.viste.has(tavolo)) return
    this.davanti = tavolo
    for (const [t, v] of this.viste) v.setVisible(t === tavolo)
    this.disponi()
    this.w.setTitle(`Banco di scultura · ${this.o.nome(tavolo)}`)
    this.viste.get(tavolo)!.webContents.focus()
    this.aggiorna()
  }

  /** Chiude una scheda (chiedendo se c'è lavoro non salvato). */
  chiudi (tavolo: string) {
    const v = this.viste.get(tavolo); if (!v) return
    v.webContents.close({ waitForBeforeUnload: true })
  }

  private togli (tavolo: string) {
    const v = this.viste.get(tavolo); if (!v) return
    const i = this.ordine.indexOf(tavolo)
    this.viste.delete(tavolo); this.ordine.splice(i, 1)
    if (!this.w.isDestroyed()) this.w.contentView.removeChildView(v)
    if (!this.ordine.length) { if (!this.w.isDestroyed()) this.w.close(); return }
    if (this.davanti === tavolo) this.attiva(this.ordine[Math.min(i, this.ordine.length - 1)]); else this.aggiorna()
  }

  /** La pagina di un tavolo, se è aperto. */
  di (tavolo: string): WebContents | undefined { return this.viste.get(tavolo)?.webContents }
  tutte (): WebContents[] { return [...this.viste.values()].map((v) => v.webContents) }

  /** Ridisegna la striscia (nomi, ordine, quale è davanti) e ricorda le schede aperte per il prossimo avvio. */
  aggiorna () {
    if (this.w.isDestroyed()) return
    const schede = this.ordine.map((t) => ({ tavolo: t, nome: this.o.nome(t), modelli: this.o.modelli(t) }))
    this.w.webContents.send('schede:stato', { schede, davanti: this.davanti })
    if (this.davanti) { this.w.setTitle(`Banco di scultura · ${this.o.nome(this.davanti)}`); try { this.o.ricorda(this.ordine, this.davanti) } catch { /* non ferma le schede */ } }
  }

  private disponi () {
    const [l, a] = this.w.getContentSize()
    for (const v of this.viste.values()) v.setBounds({ x: 0, y: ALTEZZA_STRISCIA, width: l, height: Math.max(0, a - ALTEZZA_STRISCIA) })
  }

  /** Tasti delle schede, come in un browser: Ctrl+Tab / Ctrl+Maiusc+Tab, Ctrl+1…9, Ctrl+T o Ctrl+N nuova, Ctrl+W chiude. */
  tasto (i: { key: string; control: boolean; meta: boolean; shift: boolean; alt: boolean }): boolean {
    if (!(i.control || i.meta) || i.alt) return false
    const k = i.key.toLowerCase(), n = this.ordine.length, p = this.ordine.indexOf(this.davanti)
    if (k === 'tab' && n > 1) { this.attiva(this.ordine[(p + (i.shift ? n - 1 : 1)) % n]); return true }
    if (/^[1-9]$/.test(k)) { const j = k === '9' ? n - 1 : Number(k) - 1; if (j < n) this.attiva(this.ordine[j]); return true }
    if (k === 't' || k === 'n') { void this.apri(this.o.nuovo()); return true }
    if (k === 'w') { if (this.davanti) this.chiudi(this.davanti); return true }
    return false
  }
}
