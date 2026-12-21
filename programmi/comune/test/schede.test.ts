// Prove delle schede della base comune (schede.ts) con un Electron finto: apertura, davanti, tasti, ordine, chiusura.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Schede, type PezziSchede } from '../src/schede.ts'

function finto () {
  const ascolti = new Map<string, (...a: unknown[]) => unknown>(), inviati: unknown[] = []
  class Pagina {
    url = ''; ev = new Map<string, ((...a: unknown[]) => void)[]>()
    on (e: string, f: (...a: unknown[]) => void) { this.ev.set(e, [...(this.ev.get(e) ?? []), f]) }
    emit (e: string, ...a: unknown[]) { for (const f of this.ev.get(e) ?? []) f(...a) }
    close () { this.emit('destroyed') }
    focus () {}
    async loadFile (f: string, o?: { query?: Record<string, string> }) { this.url = f + '?' + new URLSearchParams(o?.query).toString() }
    async loadURL (u: string) { this.url = u }
  }
  class Vista { webContents = new Pagina(); visibile = false; setBackgroundColor () {} setVisible (v: boolean) { this.visibile = v } setBounds () {} }
  class Finestra {
    titolo = ''; chiusa = false; ev = new Map<string, () => void>()
    webContents = { send: (_c: string, x: unknown) => { inviati.push(x) } }
    contentView = { addChildView () {}, removeChildView () {} }
    removeMenu () {} on (e: string, f: () => void) { this.ev.set(e, f) }
    async loadFile () {} isDestroyed () { return this.chiusa } close () { this.ev.get('close')?.(); this.chiusa = true; this.ev.get('closed')?.() }
    setTitle (t: string) { this.titolo = t } getContentSize () { return [800, 600] }
  }
  const e: PezziSchede = { BrowserWindow: Finestra, WebContentsView: Vista, dialog: { showMessageBoxSync: () => 0 }, ipcMain: { handle: (c, f) => { ascolti.set(c, f) } } }
  return { e, ascolti, inviati }
}

test('schede: apre, porta davanti, tasti come un browser, ordine, chiude e ricorda', async () => {
  const { e, ascolti } = finto()
  let n = 0, fine = false
  const ricordate: string[][] = [], chiuse: string[] = []
  const s = new Schede(e, { titolo: 'Banco', colore: '#b23a48', icona: 'i', preloadPagina: 'p', preloadStriscia: 'q', pagina: 'banco://app/pagina/index.html', striscia: 's.html', nome: (k) => 'nome ' + k, nuova: () => 'N' + ++n, ricorda: (a) => ricordate.push([...a]), chiusa: (k) => chiuse.push(k), allaChiusura: () => { fine = true }, query: (k) => (k === 'A' ? { modello: 'bd-1' } : {}) })
  const a = await s.apri('A'), b = await s.apri('B', false)
  assert.match((a as unknown as { url: string }).url, /^banco:\/\/app\/pagina\/index\.html\?modello=bd-1&scheda=A$/)
  assert.equal(s.chiaveDavanti, 'A'); assert.equal((s.w as unknown as { titolo: string }).titolo, 'Banco · nome A')
  assert.equal(await s.apri('A'), a, 'la stessa chiave non apre una seconda scheda')
  const t = (key: string, shift = false) => s.tasto({ key, control: true, meta: false, shift, alt: false })
  assert.ok(t('Tab')); assert.equal(s.chiaveDavanti, 'B')
  assert.ok(t('1')); assert.equal(s.chiaveDavanti, 'A')
  assert.ok(t('9')); assert.equal(s.chiaveDavanti, 'B')
  assert.ok(!s.tasto({ key: 'a', control: false, meta: false, shift: false, alt: false }))
  ascolti.get('schede:sposta')!(null, 'B', -1); assert.deepEqual(s.aperte(), ['B', 'A'])
  assert.deepEqual((ascolti.get('schede:stato')!(null) as { schede: { codice: string }[] }).schede.map((x) => x.codice), ['B', 'A'])
  assert.ok(t('t')); await new Promise((ok) => setTimeout(ok, 0)); assert.deepEqual(s.aperte(), ['B', 'A', 'N1'])
  s.chiudi('N1'); assert.deepEqual(chiuse, ['N1']); assert.deepEqual(ricordate.at(-1), ['B', 'A'])
  void b
  // chiusa la finestra intera, le schede non si dimenticano (si riaprono al prossimo avvio)
  ;(s.w as unknown as { close (): void }).close()
  assert.ok(fine); assert.deepEqual(chiuse, ['N1']); assert.deepEqual(ricordate.at(-1), ['B', 'A'])
})
