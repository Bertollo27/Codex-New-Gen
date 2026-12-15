// GUARDIA DEL CORE (Nico 15/12/2026, docs/core.md). Gira su GitHub Actions a ogni PR e a ogni commento.
// Legge i confini del core da core.json del ramo main (mai dalla PR: chi è in prova non può spostarli) e scrive lo
// stato «Guardia del core» sull'ultimo commit della PR. La regola del ramo main rende quello stato obbligatorio.
// Una PR che tocca il core passa solo con un commento del proprietario «approvo il core» scritto A MANO su GitHub
// (sito o app): i commenti dei thread di Claude portano il segno della loro app e non contano. Il sì vale solo se
// arriva dopo l'ultimo cambiamento della PR.

import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

export const CONTESTO = 'Guardia del core'
const PAROLE = /approvo\s+il\s+core/i

export interface Confini { core: string[]; fuori_dal_core?: string[]; prova?: string[] }
export interface FilePR { filename: string; status: string; previous_filename?: string }
export interface Commento { user?: { login?: string }; body?: string; created_at: string; performed_via_github_app?: unknown }

const dentro = (percorso: string, elenco: string[]) => elenco.some((p) => (p.endsWith('/') ? percorso.startsWith(p) : percorso === p))

/** Dice se un file appartiene al core secondo core.json. */
export function eCore(percorso: string, confini: Confini) {
  return dentro(percorso, confini.core) && !dentro(percorso, confini.fuori_dal_core ?? [])
}

/**
 * Il giudizio, senza rete: file della PR, commenti, proprietario e ora dell'ultimo cambiamento.
 * file: [{ filename, status, previous_filename? }]; commenti: [{ user: { login }, body, created_at, performed_via_github_app }]
 */
export function giudica({ confini, file, commenti, proprietario, ultimoCambiamento }: { confini: Confini; file: FilePR[]; commenti: Commento[]; proprietario: string; ultimoCambiamento: string }) {
  const percorsi = file.flatMap((f) => (f.previous_filename ? [f.filename, f.previous_filename] : [f.filename]))
  const core = percorsi.filter((p) => eCore(p, confini))
  if (!core.length) return { stato: 'success', descrizione: 'Il core non è toccato.', core }
  // Mai mescolare: una PR al core non cambia le simulazioni, può solo cancellarle (il processo entra nel back).
  const prova = file.filter((f) => [f.filename, f.previous_filename].some((p) => p && dentro(p, confini.prova ?? [])) && f.status !== 'removed')
  if (prova.length) return { stato: 'failure', descrizione: `PR mista: tocca il core e cambia ${prova.length} file in prova. Separale (docs/core.md).`, core }
  const si = commenti.filter((c) => c.user?.login?.toLowerCase() === proprietario.toLowerCase()
    && !c.performed_via_github_app && PAROLE.test(c.body ?? '')
    && Date.parse(c.created_at) > Date.parse(ultimoCambiamento))
  if (si.length) return { stato: 'success', descrizione: `Core approvato da ${proprietario} a mano.`, core }
  return { stato: 'failure', descrizione: `Tocca il core (${core.length} file): serve il commento a mano di ${proprietario} «approvo il core».`, core }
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

/** Quando è arrivato l'ultimo commit sul ramo della PR: l'ora della spinta, non la data scritta nel commit. */
async function oraDellaSpinta(repo: string, pr: any): Promise<string> {
  if (pr.head.repo?.full_name === repo) {
    const attivita = await gh(`/repos/${repo}/activity?ref=${encodeURIComponent(`refs/heads/${pr.head.ref}`)}&per_page=100`).catch(() => [])
    const spinta = attivita.find((a: any) => a.after === pr.head.sha)
    if (spinta) return spinta.timestamp
  }
  // Ramo di un fork o attività non trovata: l'ora più recente fra commit e PR aggiornata, la scelta più severa.
  const commit = await gh(`/repos/${repo}/commits/${pr.head.sha}`)
  return [commit.commit.committer.date, pr.updated_at].sort().at(-1)
}

async function principale() {
  const repo = process.env.GITHUB_REPOSITORY!
  const evento = JSON.parse(readFileSync(process.env.GITHUB_EVENT_PATH!, 'utf8'))
  const numero = evento.pull_request?.number ?? (evento.issue?.pull_request ? evento.issue.number : null)
  if (!numero) return console.log('Commento fuori da una PR: niente da fare.')
  const pr = await gh(`/repos/${repo}/pulls/${numero}`)
  if (pr.state !== 'open') return console.log('PR chiusa: niente da fare.')
  const confini = JSON.parse(readFileSync('core.json', 'utf8'))
  const [file, commenti, ultimoCambiamento] = await Promise.all([
    tutte(`/repos/${repo}/pulls/${numero}/files`),
    tutte(`/repos/${repo}/issues/${numero}/comments`),
    oraDellaSpinta(repo, pr),
  ])
  const esito = giudica({ confini, file, commenti, proprietario: evento.repository.owner.login, ultimoCambiamento })
  console.log(JSON.stringify({ ...esito, ultimoCambiamento }, null, 2))
  await gh(`/repos/${repo}/statuses/${pr.head.sha}`, {
    method: 'POST',
    body: JSON.stringify({ state: esito.stato, context: CONTESTO, description: esito.descrizione.slice(0, 140) }),
  })
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  principale().catch((e) => { console.error(e); process.exit(1) })
}
