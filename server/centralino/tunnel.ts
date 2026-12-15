// Il TUNNEL verso il PC del master (specs/004-telefoni-al-tavolo, Nico 15/12/2026): un programma locale, quindi passa
// dal centralino (A34). È Tailscale Funnel: un indirizzo https fisso (tipo https://pc.rete.ts.net) che porta da internet
// alla SOLA porta d'accoglienza dei giocatori, mai a quella del master. Facoltativo: si sceglie nelle Impostazioni, poi
// si apre con Avvia sessione e si chiude con Termina sessione. Ripreso da server/giocatori/tavolo.ts del Codex di prima.

import { execFile } from 'node:child_process'
import { annota, type LuogoCentralino } from './centralino.ts'

export type EsitoComando = { errore: boolean; testo: string } | null
/** Esegue tailscale; null se sul PC non c'è. Nelle prove il luogo porta un esecutore finto. */
export type Tailscale = (argomenti: string[], tempo: number) => Promise<EsitoComando>
export interface LuogoTunnel extends LuogoCentralino { tailscale?: Tailscale }
export interface EsitoTunnel { indirizzo: string | null; problema?: string; link?: string }

const COMANDI = process.platform === 'win32' ? ['C:\\Program Files\\Tailscale\\tailscale.exe', 'tailscale'] : ['tailscale']
const vero: Tailscale = (argomenti, tempo) => {
  const prova = (i: number): Promise<EsitoComando> => i >= COMANDI.length ? Promise.resolve(null) : new Promise((ok) => {
    execFile(COMANDI[i], argomenti, { timeout: tempo, windowsHide: true }, (e, out, err) => {
      if (e && (e as NodeJS.ErrnoException).code === 'ENOENT') return ok(prova(i + 1))
      ok({ errore: !!e, testo: `${out ?? ''}\n${err ?? ''}`.trim() })
    })
  })
  return prova(0)
}

/** Il Funnel apre su internet solo le porte 443, 8443 e 10000. */
const PORTE_FUNNEL = [443, 8443, 10000]
type Stato = { AllowFunnel?: Record<string, boolean>; Web?: Record<string, { Handlers?: Record<string, { Proxy?: string }> }>; TCP?: Record<string, unknown> }
const allaPorta = (proxy: string, porta: number) => new RegExp(`^(?:https?://)?(?:127\\.0\\.0\\.1|localhost)?:?${porta}/?$`).test(proxy)

/** L'indirizzo pubblico che porta alla porta d'accoglienza, dallo stato del Funnel. */
export function indirizzoDaStato(stato: unknown, porta: number): string | null {
  const s = (stato ?? {}) as Stato
  for (const [host, si] of Object.entries(s.AllowFunnel ?? {})) {
    if (!si || !allaPorta(s.Web?.[host]?.Handlers?.['/']?.Proxy ?? '', porta)) continue
    const [nome, p] = host.split(':')
    if (/^[\w.-]+$/.test(nome)) return `https://${nome}${p && p !== '443' ? `:${p}` : ''}`
  }
  return null
}
/** La prima porta del Funnel libera, o quella che porta già all'accoglienza: non si tocca ciò che il PC serve per conto suo. */
export function portaLibera(stato: unknown, nome: string, porta: number): number | null {
  const s = (stato ?? {}) as Stato
  for (const p of PORTE_FUNNEL) {
    const web = s.Web?.[`${nome}:${p}`]
    if (!web && !s.TCP?.[String(p)]) return p
    const gestori = Object.values(web?.Handlers ?? {})
    if (web && gestori.length && gestori.every((h) => allaPorta(h.Proxy ?? '', porta))) return p
  }
  return null
}
function porteNostre(stato: unknown, porta: number): number[] {
  const s = (stato ?? {}) as Stato
  return Object.entries(s.AllowFunnel ?? {}).filter(([h, si]) => si && allaPorta(s.Web?.[h]?.Handlers?.['/']?.Proxy ?? '', porta)).map(([h]) => Number(h.split(':')[1] ?? 443))
}

async function statoFunnel(ts: Tailscale): Promise<unknown> {
  const r = await ts(['funnel', 'status', '--json'], 5000)
  if (!r || r.errore) return null
  try { return JSON.parse(r.testo) } catch { return null }
}

/** Apre il tunnel verso la porta d'accoglienza; dice cosa manca se non riesce. */
export async function apri(l: LuogoTunnel, porta: number): Promise<EsitoTunnel> {
  const ts = l.tailscale ?? vero
  const esito = await (async (): Promise<EsitoTunnel> => {
    const st = await ts(['status', '--json'], 5000)
    if (!st) return { indirizzo: null, problema: 'Su questo PC non c\'è Tailscale: installalo da tailscale.com, entra con il tuo account e riprova.' }
    let nome = '', acceso = false
    try { const j = JSON.parse(st.testo) as { BackendState?: string; Self?: { DNSName?: string } }; nome = (j.Self?.DNSName ?? '').replace(/\.$/, ''); acceso = j.BackendState === 'Running' } catch { /* risposta non leggibile: spento */ }
    if (!acceso || !nome) return { indirizzo: null, problema: 'Tailscale è spento o non sei entrato: aprilo dall\'icona vicino all\'orologio, entra e riprova.' }
    const prima = await statoFunnel(ts)
    const gia = indirizzoDaStato(prima, porta)
    if (gia) return { indirizzo: gia }
    const p = portaLibera(prima, nome, porta)
    if (!p) return { indirizzo: null, problema: 'Le tre porte che Tailscale apre su internet (443, 8443 e 10000) sono già usate da altri programmi di questo PC.' }
    // se il Funnel non è ancora permesso nella rete Tailscale il comando stampa un link e aspetta: dopo 20 s lo mostriamo
    const r = await ts(['funnel', '--bg', `--https=${p}`, `http://127.0.0.1:${porta}`], 20_000)
    const fatto = indirizzoDaStato(await statoFunnel(ts), porta)
    if (fatto) return { indirizzo: fatto }
    const link = r?.testo.match(/https:\/\/login\.tailscale\.com\/\S+/)?.[0]
    if (link) return { indirizzo: null, link, problema: 'Tailscale chiede il permesso di aprire la porta dei giocatori su internet: apri il link, conferma e avvia di nuovo la sessione. Serve una volta sola.' }
    return { indirizzo: null, problema: `Tailscale non ha aperto il tunnel: ${(r?.testo || 'nessuna risposta').slice(0, 300)}` }
  })()
  annota(l, 'tunnel.apri', null, esito.indirizzo ? `aperto su ${esito.indirizzo}` : esito.problema ?? 'non aperto')
  return esito
}

/** Chiude le porte del Funnel che portano all'accoglienza (e solo quelle). */
export async function chiudi(l: LuogoTunnel, porta: number): Promise<void> {
  const ts = l.tailscale ?? vero
  const nostre = porteNostre(await statoFunnel(ts), porta)
  for (const p of nostre) await ts(['funnel', `--https=${p}`, 'off'], 15_000)
  if (nostre.length) annota(l, 'tunnel.chiudi', null, `chiuse le porte ${nostre.join(', ')}`)
}
