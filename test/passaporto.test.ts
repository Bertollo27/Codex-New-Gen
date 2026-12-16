// PASSAPORTO ANTI VIBE CODING (VibeRight, strato Rifinito; Nico 17/12/2026, thread «Blindare il filtro sul core di NG»).
// Il core accetta solo pezzi rifiniti: qui girano in automatico i controlli del passaporto che si possono misurare.
// Gli altri (funzioni non richieste, casi limite provati sul vero, convalida degli ingressi, schemi) li dichiara il
// riquadro «Passaporto» di ogni PR al core, che la Guardia pretende (docs/core.md, docs/schede/passaporto.md).
// Il DEBITO di prima (test/passaporto-debito.json) è congelato: non può crescere, e quando un pezzo si rifinisce la
// voce si toglie dall'elenco nella stessa PR. Mai alzare il debito per avere il verde.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync, readdirSync } from 'node:fs'
import { catalogo } from '../server/azioni/indice.ts'

const RIGHE_MAX = 400 // righe per file (profilo di NG, 17/12/2026)
const FINESTRA = 6 // righe uguali di fila che fanno un doppione

const tracciati = execFileSync('git', ['ls-files'], { encoding: 'utf8' }).split('\n').filter(Boolean)
const codice = tracciati.filter((f) => /\.tsx?$/.test(f))
const delCore = codice.filter((f) => /^(server|condiviso)\//.test(f))
const testo = (f: string) => readFileSync(f, 'utf8')
const conta = (elenco: string[]) => elenco.reduce<Record<string, number>>((n, f) => ((n[f] = (n[f] ?? 0) + 1), n), {})

/** Le misure del passaporto sul codice di oggi: ogni voce è un difetto da togliere. */
export function misura() {
  const testi = Object.fromEntries(codice.map((f) => [f, testo(f)]))
  const lunghi = Object.fromEntries([...delCore, ...codice.filter((f) => /^(test|\.github)\//.test(f))].map((f) => [f, testi[f].split('\n').length]).filter(([, n]) => (n as number) > RIGHE_MAX))
  const ingoiati: string[] = []
  const stato: string[] = []
  for (const f of delCore) for (const r of testi[f].split('\n')) {
    if (/catch\s*(\([^)]*\))?\s*\{\s*(\}|return\s*(null|''|false|undefined|\[\]|\{\})?\s*;?\s*\}|continue\s*;?\s*\}|\/\*[^*]*\*\/\s*\})/.test(r) || /\.catch\(\(\)\s*=>\s*(\{\s*\}|null|undefined)\)/.test(r)) ingoiati.push(f)
    if (f.startsWith('server/') && /^(export\s+)?let\s/.test(r)) stato.push(f)
  }
  const morti: string[] = []
  for (const f of delCore) for (const m of testi[f].matchAll(/^export\s+(?:async\s+)?(?:function|const|class|let|interface|type)\s+(\w+)/gm)) {
    const nome = new RegExp(`\\b${m[1]}\\b`)
    if (!codice.some((g) => g !== f && nome.test(testi[g]))) morti.push(`${f}#${m[1]}`)
  }
  const finestre = new Map<string, string[]>()
  for (const f of delCore) {
    const r = testi[f].split('\n').map((x) => x.trim()).filter((x) => x.length > 3 && !x.startsWith('//') && !x.startsWith('import'))
    for (let i = 0; i + FINESTRA <= r.length; i++) {
      const k = r.slice(i, i + FINESTRA).join('\n')
      if (k.length >= 150) (finestre.get(k) ?? finestre.set(k, []).get(k)!).push(f)
    }
  }
  const doppioni = [...new Set([...finestre.values()].filter((v) => v.length > 1).map((v) => v.sort().join(' = ')))].sort()
  const prove = tracciati.filter((f) => /(^|\/)test\/.*\.test\.ts$/.test(f)).map(testo).join('\n')
  const azioniSenzaProva = catalogo().map((a) => a.nome).filter((n) => !prove.includes(`'${n}'`)).sort()
  const schede = readdirSync('docs/schede').map((f) => testo(`docs/schede/${f}`)).join('\n')
  const cartelle = [...new Set(tracciati.filter((f) => /^server\/[^/]+\//.test(f)).map((f) => f.split('/').slice(0, 2).join('/') + '/')), 'condiviso/']
  return {
    lunghi,
    ingoiati: conta(ingoiati),
    stato: conta(stato),
    morti: morti.sort(),
    doppioni,
    azioniSenzaProva,
    senzaScheda: cartelle.filter((c) => !schede.includes(c)).sort(),
  }
}

const debito = JSON.parse(testo('test/passaporto-debito.json')) as ReturnType<typeof misura>
const oggi = misura()

// Le voci sistemate non bloccano: una PR fuori dal core (per esempio una pagina che usa un tipo) può sistemarne una
// senza toccare il file del debito, che è core. Si segnalano e si tolgono alla prossima PR al core.
const sistemate: string[] = []

/** Un elenco del debito: niente di nuovo; le voci sistemate si annotano per toglierle dal file. */
function elencoCongelato(nome: string, ora: string[], prima: string[], come: string) {
  const nuovi = ora.filter((x) => !prima.includes(x))
  assert.deepEqual(nuovi, [], `${nome}: ${come}`)
  for (const x of prima.filter((x) => !ora.includes(x))) sistemate.push(`${nome}: ${x}`)
}
/** Un conteggio per file del debito: non sale; quando scende, si annota per abbassarlo nel file. */
function conteggioCongelato(nome: string, ora: Record<string, number>, prima: Record<string, number>, come: string) {
  for (const [f, n] of Object.entries(ora)) assert.ok(n <= (prima[f] ?? 0), `${nome}: ${f} ne ha ${n}, il massimo è ${prima[f] ?? 0}. ${come}`)
  for (const [f, n] of Object.entries(prima)) if ((ora[f] ?? 0) < n) sistemate.push(`${nome}: ${f} da ${n} a ${ora[f] ?? 0}`)
}

test('passaporto · file e funzioni giganti: al massimo 400 righe per file del core', () => {
  conteggioCongelato('righe', oggi.lunghi, debito.lunghi, 'Dividi il file per argomento.')
})

test('passaporto · doppioni: nessun blocco di righe ripetuto nel core', () => {
  elencoCongelato('doppioni', oggi.doppioni, debito.doppioni, 'Metti il blocco in una funzione sola e chiamala da tutte e due le parti.')
})

test('passaporto · codice morto: ogni nome esportato dal core è usato da qualcuno', () => {
  elencoCongelato('codice morto', oggi.morti, debito.morti, 'Togli l\'esportazione o il codice che nessuno usa.')
})

test('passaporto · errori ingoiati: nessun catch che tace', () => {
  conteggioCongelato('errori ingoiati', oggi.ingoiati, debito.ingoiati, 'Rilancia con un codice (condiviso/errori.ts) o scrivi nel registro perché si ignora.')
})

test('passaporto · stato nascosto: niente variabili di modulo nel server', () => {
  conteggioCongelato('stato nascosto', oggi.stato, debito.stato, 'Lo stato passa dal nucleo o dal contesto dell\'azione.')
})

test('passaporto · prove vere: ogni azione del catalogo è chiamata per nome da una prova', () => {
  elencoCongelato('azioni senza prova', oggi.azioniSenzaProva, debito.azioniSenzaProva, 'Scrivi la prova dell\'azione con un caso limite e un caso d\'errore.')
})

test('passaporto · scheda del pezzo: ogni cartella del core ha la sua scheda in docs/schede/', () => {
  elencoCongelato('senza scheda', oggi.senzaScheda, debito.senzaScheda, 'Scrivi la scheda (cosa fa, perché, decisioni) e nomina la cartella.')
})

test('passaporto · sicurezza: niente eval né new Function nel core', () => {
  assert.deepEqual(delCore.filter((f) => /\beval\(|new Function\(/.test(testo(f))), [])
})

test('passaporto · dipendenze: versione fissata e perché scritto in docs/dipendenze.md', () => {
  const pacchetto = JSON.parse(testo('package.json'))
  const motivi = testo('docs/dipendenze.md')
  for (const parte of ['dependencies', 'devDependencies']) for (const [nome, versione] of Object.entries(pacchetto[parte] ?? {})) {
    assert.match(versione as string, /^\d+\.\d+\.\d+$/, `${nome}: versione esatta, senza ^ o ~`)
    assert.ok(motivi.includes(`| ${nome} |`), `${nome}: scrivi il perché in docs/dipendenze.md`)
  }
})

test('passaporto · analisi statica: TypeScript in modalità rigorosa', () => {
  assert.equal(JSON.parse(testo('tsconfig.json')).compilerOptions.strict, true)
})

test.after(() => {
  if (sistemate.length) console.log(`Passaporto: debito sceso, da togliere da test/passaporto-debito.json alla prossima PR al core:\n- ${sistemate.join('\n- ')}`)
})
