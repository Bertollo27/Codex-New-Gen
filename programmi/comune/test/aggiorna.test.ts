// Prove dell'aggiornamento all'avvio (aggiorna.ts) con comandi finti: nessun git né npm veri.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { aggiornaAllAvvio, codifica, comandoInstalla, comandoLancio, piuNuova, type Ambiente } from '../src/aggiorna.ts'

test('versioni a numeri', () => {
  assert.ok(piuNuova('0.5.10', '0.5.9')); assert.ok(piuNuova('1.0', '0.9.9')); assert.ok(!piuNuova('0.5.3', '0.5.3')); assert.ok(!piuNuova('0.5.2', '0.5.3'))
})

function ambiente (versioneRemota: string, guasto?: string) {
  const imp = mkdtempSync(join(tmpdir(), 'agg-')), sorg = mkdtempSync(join(tmpdir(), 'sorg-')), comandi: string[] = [], avvisi: string[] = []
  writeFileSync(join(imp, 'aggiornamento.json'), JSON.stringify({ sorgente: sorg, programma: 'programmi/banco' }))
  const a: Ambiente = {
    versione: '0.5.3', impostazioni: imp, eseguibile: join(sorg, 'Banco.exe'), installato: true, avvisa: (t) => avvisi.push(t), adesso: () => 1000,
    esegui: async (c, args) => {
      const riga = `${c} ${args.join(' ')}`; comandi.push(riga)
      if (guasto && riga.includes(guasto)) throw new Error('guasto finto')
      if (args[0] === 'show') return JSON.stringify({ version: versioneRemota })
      if (args[0] === 'rev-parse' && args[1] === '--show-toplevel') return sorg
      if (riga === 'npm run installatore') { mkdirSync(join(sorg, 'programmi/banco/installatore'), { recursive: true }); writeFileSync(join(sorg, 'programmi/banco/installatore', `Banco Setup ${versioneRemota}.exe`), 'x') }
      return 'abc'
    }
  }
  return { a, comandi, avvisi, imp }
}

test('stessa versione: niente da fare; senza impostazioni o non installato: saltato', async () => {
  const { a, comandi } = ambiente('0.5.3')
  assert.equal((await aggiornaAllAvvio(a)).stato, 'uguale'); assert.ok(!comandi.some((c) => c.startsWith('npm')))
  assert.equal((await aggiornaAllAvvio({ ...a, installato: false })).stato, 'saltato')
  assert.equal((await aggiornaAllAvvio({ ...a, impostazioni: mkdtempSync(join(tmpdir(), 'vuota-')) })).stato, 'saltato')
})

test('versione nuova: avanza la sorgente, costruisce l\'installatore e lo trova; un errore apre il programma com\'è e non riprova subito', async () => {
  const { a, comandi, avvisi } = ambiente('0.6.0')
  const lanciati: string[] = []
  const r = await aggiornaAllAvvio({ ...a, lancia: async (exe) => { lanciati.push(exe) } })
  assert.equal(r.stato, 'aggiornato'); assert.equal(lanciati.length, 1)
  assert.ok(comandi.includes('git merge --ff-only --quiet origin/main')); assert.ok(comandi.includes('npm run installatore'))
  assert.ok(avvisi[0].includes('0.6.0'))
  if (r.stato === 'aggiornato') assert.match(r.installatore, /Setup 0\.6\.0\.exe$/)
  const g = ambiente('0.7.0', 'npm run installatore')
  const e1 = await aggiornaAllAvvio(g.a); assert.equal(e1.stato, 'saltato'); assert.match((e1 as { nota: string }).nota, /non riuscito/)
  const e2 = await aggiornaAllAvvio(g.a); assert.match((e2 as { nota: string }).nota, /da poco/)
  const e3 = await aggiornaAllAvvio({ ...g.a, adesso: () => 1000 + 7 * 3600e3, esegui: async (c, args) => { if (c === 'npm') throw new Error('ancora'); return args[0] === 'show' ? JSON.stringify({ version: '0.7.0' }) : 'x' } })
  assert.match((e3 as { nota: string }).nota, /non riuscito/)
})

test('senza rete: il programma si apre com\'è', async () => {
  const { a } = ambiente('0.6.0', 'git fetch')
  const r = await aggiornaAllAvvio(a); assert.equal(r.stato, 'saltato'); assert.match((r as { nota: string }).nota, /rete/)
})

test('il comando d\'installazione aspetta la chiusura, installa in silenzio nella stessa cartella e riapre', () => {
  const c = comandoInstalla(42, "C:\\Prog\\Banco Setup 0.6.0.exe", "C:\\Users\\n\\AppData\\Local\\Programs\\Banco di Dissezione\\Banco di Dissezione.exe", 'C:\\Users\\n\\AppData\\Roaming\\banco\\aggiornamento.log')
  const righe = c.split('\n')
  assert.match(righe[0], /^Start-Transcript -Path 'C:.*aggiornamento\.log' -Append/)
  assert.match(righe[1], /^Wait-Process -Id 42/)
  assert.ok(righe.some((r) => /\$_\.Path -eq \$exe/.test(r)), 'aspetta anche i processi d\'aiuto')
  assert.match(c, /'\/S', '\/D=C:\\Users\\n\\AppData\\Local\\Programs\\Banco di Dissezione'/)
  assert.match(c, /-PassThru/); assert.match(c, /ExitCode/)
  assert.match(c, /Start-Process -FilePath 'C:\\Users.*Dissezione\.exe' -WorkingDirectory 'C:\\Users[^']*'\n"riaperto"/)
  assert.match(righe.at(-1)!, /^Stop-Transcript/)
})

test('lo script parte con WMI fuori dal job del programma, codificato (niente virgolette rotte)', () => {
  const script = comandoInstalla(7, "C:\\l'apostrofo\\Setup.exe", 'C:\\P\\x.exe')
  const l = comandoLancio(script)
  assert.match(l, /Invoke-CimMethod -ClassName Win32_Process -MethodName Create/)
  assert.match(l, /ReturnValue -ne 0\) \{ exit 1 \}/)
  const b64 = /-EncodedCommand ([A-Za-z0-9+/=]+)'/.exec(l)![1]
  assert.equal(Buffer.from(b64, 'base64').toString('utf16le'), script)
  assert.equal(codifica('ab'), Buffer.from('ab', 'utf16le').toString('base64'))
  assert.ok(l.length < 32000, 'sta nella riga di comando di Windows')
})

test('il registro dell\'aggiornamento finisce nelle impostazioni del programma', async () => {
  const { a } = ambiente('0.6.0')
  let reg = ''
  const r = await aggiornaAllAvvio({ ...a, lancia: async (_e, _x, registro) => { reg = registro ?? '' } })
  assert.equal(r.stato, 'aggiornato'); assert.equal(reg, join(a.impostazioni, 'aggiornamento.log'))
})
