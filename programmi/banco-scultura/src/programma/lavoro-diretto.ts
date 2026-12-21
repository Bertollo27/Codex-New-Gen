// IL LAVORO DIRETTO DI CLAUDE nel programma: ogni secondo guarda la porta, esegue i comandi in ordine e avvisa le
// finestre. Le azioni sono quelle della pagina (stessi controlli); in più: aprire una finestra, fotografarla da una
// vista, lanciare uno script del cassetto (e mettere sul tavolo i modelli che produce).
import type { BrowserWindow, WebContents } from 'electron'
import { writeFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Contesto } from '../laboratorio/archivio.ts'
import { esegui } from '../laboratorio/azioni.ts'
import { ErroreComune } from '../laboratorio/errori.ts'
import * as P from '../laboratorio/porta.ts'
import * as S from '../laboratorio/script.ts'
import { metti } from '../laboratorio/tavolo.ts'

export interface Ambiente {
  ctx: Contesto
  cartelleScript: string[]
  programmi: () => S.Programmi
  finestra: (tavolo?: string, nome?: string) => Promise<WebContents>   // apre (o porta davanti) la scheda del tavolo
  finestraDi: (tavolo: string) => WebContents | undefined
  davanti: (tavolo: string) => void                                     // porta davanti la scheda (per la foto)
  qualeDavanti: () => string                                            // il tavolo della scheda davanti ('' se nessuna)
  cornice: () => BrowserWindow                                          // l'unica finestra del banco
  tutte: () => WebContents[]
  dopoCambio: () => void                                                // rinfresca i nomi delle schede
}

const aspetta = (ms: number) => new Promise((ok) => setTimeout(ok, ms))

async function esegui1 (a: Ambiente, c: P.Comando): Promise<{ valore: unknown; extra?: Record<string, unknown> }> {
  const d = c.dati
  const avvisaTutte = () => { for (const w of a.tutte()) w.send('scultura:evento', { tipo: 'aggiorna' }); a.dopoCambio() }
  // finestra.apri = apre il tavolo in una scheda della finestra del banco (nome facoltativo: il nome della scheda)
  if (c.comando === 'finestra.apri') { await a.finestra(typeof d.tavolo === 'string' ? d.tavolo : undefined, typeof d.nome === 'string' ? d.nome : undefined); return { valore: { aperta: true, titolo: a.cornice().getTitle() } } }
  if (c.comando === 'finestra.foto') {
    const tav = typeof d.tavolo === 'string' && d.tavolo ? d.tavolo : a.qualeDavanti()   // senza tavolo: la scheda davanti
    const vista = typeof d.vista === 'string' && (P.VISTE as readonly string[]).includes(d.vista) ? d.vista : 'fronte'
    const w = a.finestraDi(tav) ?? (tav ? await a.finestra(tav) : undefined)
    if (!w) throw new ErroreComune(`Nessuna scheda per il tavolo ${tav || '(non detto)'}`, 'BS-0013')
    // una finestra coperta o ridotta (o una scheda dietro) non si disegna e la foto fallisce: davanti prima
    const f = a.cornice()
    if (f.isMinimized()) f.restore()
    f.showInactive(); f.moveTop(); a.davanti(tav)
    w.send('scultura:evento', { tipo: 'vista', vista })
    await aspetta(typeof d.attesa === 'number' ? Math.min(30_000, Math.max(200, d.attesa)) : 1200)
    const png = (await w.capturePage()).toPNG(), file = P.filePng(a.ctx, c.nome)
    writeFileSync(file, png)
    return { valore: { foto: file, vista }, extra: { foto: `${c.nome}.png` } }
  }
  if (c.comando === 'script.elenco') return { valore: S.elenco(a.cartelleScript).map(({ nome, descrizione, motore, argomenti }) => ({ nome, descrizione, motore, argomenti })) }
  if (c.comando === 'script.lancia') {
    const l = await S.lancia(a.ctx, a.cartelleScript, a.programmi(), d.nome, d.argomenti)
    let modello: unknown
    const glb = (l.file ?? []).filter((f) => /\.(glb|gltf|obj|stl)$/i.test(f))
    if (l.uscita === 0 && typeof d.tavolo === 'string' && glb.length) { modello = await metti(a.ctx, d.tavolo, glb.map((f) => join(l.cartella, f)), typeof d.nomeModello === 'string' ? d.nomeModello : undefined); avvisaTutte() }
    return { valore: { ...l, ...(modello ? { modello } : {}) } }
  }
  const v = await esegui(a.ctx, c.comando, d)
  if (!c.comando.endsWith('.elenco') && !c.comando.endsWith('.leggi') && c.comando !== 'tavolo.file' && c.comando !== 'scultura.apri' && c.comando !== 'studio.sfoglia') avvisaTutte()
  return { valore: c.comando === 'tavolo.file' ? '(i byte dei file non passano dalla porta)' : v }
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
          const err = e instanceof ErroreComune ? { errore: e.message, codice: e.codice } : { errore: String((e as Error)?.message ?? e), codice: 'BS-0009' }
          P.chiudi(a.ctx, nome, { ok: false, ...err })
        }
      }
    } finally { occupata = false }
  }, 1000)
}
