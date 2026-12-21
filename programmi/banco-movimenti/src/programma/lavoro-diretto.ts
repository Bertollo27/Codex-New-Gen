// IL LAVORO DIRETTO DI CLAUDE nel programma: ogni secondo guarda la porta, esegue i comandi in ordine e avvisa le
// schede. Le azioni sono quelle della pagina; in più: aprire un set intero, aprire una scheda, fotografarla.
import type { BrowserWindow, WebContents } from 'electron'
import { writeFileSync } from 'node:fs'
import type { Contesto } from '../laboratorio/archivio.ts'
import { esegui, SOLO_LETTURA } from '../laboratorio/azioni.ts'
import { ErroreComune } from '../laboratorio/errori.ts'
import * as P from '../laboratorio/porta.ts'
import * as SET from '../laboratorio/set.ts'

export interface Ambiente {
  ctx: Contesto
  scheda: (tavolo: string, davanti?: boolean) => Promise<WebContents>   // apre (o porta davanti) la scheda del tavolo
  di: (tavolo: string) => WebContents | undefined
  davanti: (tavolo: string) => void
  cornice: () => BrowserWindow | undefined
  tutte: () => WebContents[]
  dopoCambio: () => void                                                // rinfresca i nomi delle schede
  attendiFoto: Map<string, (dataUrl: string) => void>                   // le foto chieste alle pagine, in attesa
}

const aspetta = (ms: number) => new Promise((ok) => setTimeout(ok, ms))

async function esegui1 (a: Ambiente, c: P.Comando): Promise<{ valore: unknown; extra?: Record<string, unknown> }> {
  const d = c.dati
  const avvisa = (tavolo?: string) => { for (const w of a.tutte()) w.send('movimenti:evento', { tipo: 'aggiorna', tavolo }); a.dopoCambio() }
  if (c.comando === 'set.apri') {
    const t = SET.apri(a.ctx, d)
    await a.scheda(t.codice, true); a.dopoCambio()
    return { valore: t }
  }
  if (c.comando === 'finestra.apri') {
    let t = typeof d.tavolo === 'string' ? d.tavolo : ''
    if (!t) t = (esegui(a.ctx, 'tavolo.nuovo', { nome: d.nome }) as { codice: string }).codice
    else if (typeof d.nome === 'string') esegui(a.ctx, 'tavolo.nome', { tavolo: t, nome: d.nome })
    await a.scheda(t, true); a.dopoCambio()
    return { valore: { tavolo: t, titolo: a.cornice()?.getTitle() } }
  }
  if (c.comando === 'finestra.foto') {
    const tav = typeof d.tavolo === 'string' ? d.tavolo : ''
    const vista = typeof d.vista === 'string' && (P.VISTE as readonly string[]).includes(d.vista) ? d.vista : 'com-è'
    const w = a.di(tav) ?? (tav ? await a.scheda(tav, true) : undefined)
    if (!w) throw new ErroreComune(`Nessuna scheda per il tavolo ${tav || '(non detto)'}`, 'MV-0006')
    // la vista 3D la disegna la pagina e la manda come PNG: va anche con la finestra coperta da un'altra (pc2 21/12:
    // capturePage falliva con «Current display surface not available for capture»)
    a.davanti(tav)
    const attesa = typeof d.attesa === 'number' ? Math.min(30_000, Math.max(200, d.attesa)) : 1500
    await aspetta(attesa)
    const richiesta = `${c.nome}-${Date.now()}`
    const png = await new Promise<Buffer>((ok, no) => {
      const t = setTimeout(() => { a.attendiFoto.delete(richiesta); no(new ErroreComune('La scheda non ha mandato la foto entro 10 s', 'MV-0006')) }, 10_000)
      a.attendiFoto.set(richiesta, (dataUrl) => { clearTimeout(t); ok(Buffer.from(dataUrl.replace(/^data:image\/png;base64,/, ''), 'base64')) })
      w.send('movimenti:evento', { tipo: 'foto', richiesta, vista, ...(typeof d.tempo === 'number' ? { tempo: d.tempo } : {}) })
    })
    const file = P.filePng(a.ctx, c.nome)
    writeFileSync(file, png)
    return { valore: { foto: file, vista }, extra: { foto: `${c.nome}.png` } }
  }
  const v = esegui(a.ctx, c.comando, d)
  if (!SOLO_LETTURA.has(c.comando)) avvisa(typeof d.tavolo === 'string' ? d.tavolo : undefined)
  return { valore: c.comando === 'tavolo.file' || c.comando === 'libreria.anteprima' ? '(i byte non passano dalla porta)' : v }
}

/** Avvia la porta: un giro al secondo, un comando alla volta. */
export function avviaPorta (a: Ambiente) {
  P.preparaPorta(a.ctx)
  let occupata = false
  setInterval(async () => {
    if (occupata) return
    occupata = true
    try {
      for (const nome of P.inAttesa(a.ctx)) {
        try {
          const c = P.leggiComando(a.ctx, nome), { valore, extra } = await esegui1(a, c)
          P.chiudi(a.ctx, nome, { ok: true, valore }, extra)
        } catch (e) {
          const err = e instanceof ErroreComune ? { errore: e.message, codice: e.codice } : { errore: String((e as Error)?.message ?? e), codice: 'MV-0001' }
          P.chiudi(a.ctx, nome, { ok: false, ...err })
        }
      }
    } finally { occupata = false }
  }, 1000)
}
