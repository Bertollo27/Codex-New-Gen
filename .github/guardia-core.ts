// GUARDIA DEL CORE (Nico 15/12/2026, regola A44, docs/core.md). Gira a ogni PR e a ogni modifica della sua descrizione.
// Legge i confini del core da core.json del ramo main (mai dalla PR: chi è in prova non può spostarli) e scrive lo
// stato «Guardia del core» sull'ultimo commit della PR. Una PR che tocca il core passa solo se la sua descrizione ha il
// riquadro «Approvazione del core» completo: demo, analisi (perché, cosa tocca, rischi, alternative), il riferimento
// alla conferma di Nico in chat e la versione esatta che ha approvato. Un commit arrivato dopo la conferma cambia la
// versione e la PR torna bloccata finché Nico non riconferma.
// RIALLINEAMENTO (reparto Collaudo, 17/12/2026): un file del core che nella PR è identico a quello del ramo main non è
// una modifica nuova, è core già approvato che arriva su un ramo di distretto o di cantiere: non chiede il riquadro.

import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

export const CONTESTO = 'Guardia del core'
export const VOCI = ['Demo', 'Perché', 'Cosa tocca', 'Rischi', 'Alternative', 'Conferma', 'Versione'] as const
// Il passaporto anti vibe coding di VibeRight (Nico 17/12/2026): il core accetta solo pezzi rifiniti. Ogni voce dice
// «verde» con la prova, oppure «eccezione» col riferimento al sì di Nico (docs/schede/passaporto.md).
export const PASSAPORTO = ['Pagina', 'Doppioni', 'Forme', 'Sicurezza', 'Prove', 'Tempi', 'Dipendenze', 'Errori', 'Solo la scheda', 'Scheda', 'Lunghezza', 'Stato', 'Avvio'] as const

export interface Confini { core: string[]; fuori_dal_core?: string[]; prova?: string[] }
export interface FilePR { filename: string; status: string; previous_filename?: string }

const dentro = (percorso: string, elenco: string[]) => elenco.some((p) => (p.endsWith('/') ? percorso.startsWith(p) : percorso === p))

/** Dice se un file appartiene al core secondo core.json. */
export function eCore(percorso: string, confini: Confini) {
  return dentro(percorso, confini.core) && !dentro(percorso, confini.fuori_dal_core ?? [])
}

/** Le voci di un riquadro «## Titolo» nella descrizione della PR (righe «- Voce: testo»). */
export function leggiRiquadro(descrizione: string, titolo: string): Record<string, string> | null {
  const m = new RegExp(`^##\\s*${titolo}\\s*$([\\s\\S]*?)(?=^##\\s|(?![\\s\\S]))`, 'im').exec(descrizione ?? '')
  if (!m) return null
  const voci: Record<string, string> = {}
  for (const riga of m[1].split('\n')) {
    const r = /^\s*[-*]\s*\**([^:*]+?)\**\s*:\s*(.+?)\s*$/.exec(riga)
    if (r) voci[r[1].trim().toLowerCase()] = r[2]
  }
  return voci
}

/** Le voci del riquadro «## Approvazione del core». */
export const leggiApprovazione = (descrizione: string) => leggiRiquadro(descrizione, 'Approvazione del core')

/** I percorsi del core che la PR tocca (anche il nome di prima di uno spostamento). */
export function percorsiCore(file: FilePR[], confini: Confini) {
  return file.flatMap((f) => (f.previous_filename ? [f.filename, f.previous_filename] : [f.filename])).filter((p) => eCore(p, confini))
}

/** Il giudizio, senza rete: file della PR, descrizione, commit in cima e i file del core identici a main. */
export function giudica({ confini, file, descrizione, versione, ugualiAMain = [] }: { confini: Confini; file: FilePR[]; descrizione: string; versione: string; ugualiAMain?: string[] }) {
  const tutti = percorsiCore(file, confini)
  const core = tutti.filter((p) => !ugualiAMain.includes(p))
  if (!tutti.length) return { stato: 'success', descrizione: 'Il core non è toccato.', core }
  if (!core.length) return { stato: 'success', descrizione: `Riallineamento: i ${tutti.length} file del core sono identici a main, già approvati.`, core }
  // Mai mescolare: una PR al core non cambia le simulazioni, può solo cancellarle (il processo entra nel back).
  const prova = file.filter((f) => [f.filename, f.previous_filename].some((p) => p && dentro(p, confini.prova ?? [])) && f.status !== 'removed')
  if (prova.length) return { stato: 'failure', descrizione: `PR mista: tocca il core e cambia ${prova.length} file in prova. Separale (docs/core.md).`, core }
  const voci = leggiApprovazione(descrizione)
  if (!voci) return { stato: 'failure', descrizione: `Tocca il core (${core.length} file): manca il riquadro «Approvazione del core» (docs/core.md).`, core }
  const mancano = VOCI.filter((v) => !(voci[v.toLowerCase()] ?? '').replace(/[`_*\s….-]/g, ''))
  if (mancano.length) return { stato: 'failure', descrizione: `Approvazione del core incompleta: manca ${mancano.join(', ')}.`, core }
  const passaporto = leggiRiquadro(descrizione, 'Passaporto')
  if (!passaporto) return { stato: 'failure', descrizione: 'Tocca il core: manca il riquadro «Passaporto» con i 13 controlli (docs/schede/passaporto.md).', core }
  const rossi = PASSAPORTO.filter((v) => !/^\s*\**\s*(verde|eccezione)\b.{3,}/i.test(passaporto[v.toLowerCase()] ?? ''))
  if (rossi.length) return { stato: 'failure', descrizione: `Passaporto non verde: ${rossi.join(', ')} (serve «verde» con la prova o «eccezione» approvata).`, core }
  const sha = /\b([0-9a-f]{7,40})\b/i.exec(voci.versione)?.[1]?.toLowerCase()
  if (!sha || !versione.toLowerCase().startsWith(sha)) return { stato: 'failure', descrizione: `La versione approvata non è l'ultima (${versione.slice(0, 7)}): serve una nuova conferma di Nico.`, core }
  return { stato: 'success', descrizione: `Modifica al core approvata da Nico (${sha.slice(0, 7)}).`, core }
}

async function gh(percorso: string, opzioni: RequestInit = {}): Promise<any> {
  const r = await fetch(`https://api.github.com${percorso}`, {
    ...opzioni,
    headers: { authorization: `Bearer ${process.env.GITHUB_TOKEN}`, accept: 'application/vnd.github+json', 'x-github-api-version': '2022-11-28', ...(opzioni.headers as Record<string, string> ?? {}) },
  })
  if (!r.ok) throw new Error(`${opzioni.method ?? 'GET'} ${percorso}: ${r.status} ${await r.text()}`)
  return r.status === 204 ? null : r.json()
}

async function tutte(percorso: string) {
  const voci: any[] = []
  for (let pagina = 1; ; pagina++) {
    const parte = await gh(`${percorso}${percorso.includes('?') ? '&' : '?'}per_page=100&page=${pagina}`)
    voci.push(...parte)
    if (parte.length < 100) return voci
  }
}

/** L'impronta (sha del blob) di un file a un commit, o null se lì il file non c'è. */
async function impronta(repo: string, percorso: string, ref: string): Promise<string | null> {
  try {
    const voce = await gh(`/repos/${repo}/contents/${percorso.split('/').map(encodeURIComponent).join('/')}?ref=${ref}`)
    return Array.isArray(voce) ? null : voce.sha
  } catch (e) {
    if (String(e).includes(': 404 ')) return null
    throw e
  }
}

/** I file del core della PR che in cima alla PR sono identici (o assenti allo stesso modo) al ramo main. */
async function identiciAMain(repo: string, percorsi: string[], cima: string, main: string) {
  const uguali: string[] = []
  for (const p of percorsi) if ((await impronta(repo, p, cima)) === (await impronta(repo, p, main))) uguali.push(p)
  return uguali
}

async function principale() {
  const repo = process.env.GITHUB_REPOSITORY!
  const evento = JSON.parse(readFileSync(process.env.GITHUB_EVENT_PATH!, 'utf8'))
  const numero = evento.pull_request?.number
  if (!numero) return console.log('Evento fuori da una PR: niente da fare.')
  const pr = await gh(`/repos/${repo}/pulls/${numero}`)
  if (pr.state !== 'open') return console.log('PR chiusa: niente da fare.')
  const confini = JSON.parse(readFileSync('core.json', 'utf8'))
  const file = await tutte(`/repos/${repo}/pulls/${numero}/files`)
  const main = (await gh(`/repos/${repo}/branches/${encodeURIComponent(evento.repository.default_branch)}`)).commit.sha
  const ugualiAMain = await identiciAMain(repo, percorsiCore(file, confini), pr.head.sha, main)
  const esito = giudica({ confini, file, descrizione: pr.body ?? '', versione: pr.head.sha, ugualiAMain })
  console.log(JSON.stringify(esito, null, 2))
  await gh(`/repos/${repo}/statuses/${pr.head.sha}`, {
    method: 'POST',
    body: JSON.stringify({ state: esito.stato, context: CONTESTO, description: esito.descrizione.slice(0, 140) }),
  })
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  principale().catch((e) => { console.error(e); process.exit(1) })
}
