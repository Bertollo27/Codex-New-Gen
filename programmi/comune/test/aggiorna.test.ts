// Prove dell'aggiornamento in sottofondo (aggiorna.ts) con comandi finti: nessun git, npm o robocopy veri.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { utimesSync } from 'node:fs'
import { codifica, codiceAvvisoBloccato, comandoInstalla, pulisciInstallatori, comandoLancio, comandoScambio, piuNuova, preparaInSottofondo, soloRigenerati, type Ambiente } from '../src/aggiorna.ts'

test('versioni a numeri', () => {
  assert.ok(piuNuova('0.5.10', '0.5.9')); assert.ok(piuNuova('1.0', '0.9.9')); assert.ok(!piuNuova('0.5.3', '0.5.3')); assert.ok(!piuNuova('0.5.2', '0.5.3'))
})

function ambiente (versioneRemota: string, guasto?: string, conPacchetto = true) {
  const imp = mkdtempSync(join(tmpdir(), 'agg-')), sorg = mkdtempSync(join(tmpdir(), 'sorg-')), comandi: string[] = [], script: string[] = [], copie: string[][] = []
  const prog = join(sorg, 'programmi/banco'); mkdirSync(join(prog, 'node_modules'), { recursive: true })
  writeFileSync(join(prog, 'package.json'), JSON.stringify({ version: versioneRemota, scripts: conPacchetto ? { pacchetto: 'x', installatore: 'y' } : { installatore: 'y' } }))
  writeFileSync(join(imp, 'aggiornamento.json'), JSON.stringify({ sorgente: sorg, programma: 'programmi/banco' }))
  const a: Ambiente = {
    versione: '0.5.3', impostazioni: imp, eseguibile: 'C:\\Users\\n\\AppData\\Local\\Programs\\Banco\\Banco.exe', installato: true, pid: 42, adesso: () => 1000,
    scrivibile: () => true, copia: async (da, x) => { copie.push([da, x]) }, lancia: async (sc) => { script.push(sc) },
    esegui: async (c, args) => {
      const riga = `${c} ${args.join(' ')}`; comandi.push(riga)
      if (guasto && riga.includes(guasto)) throw new Error('guasto finto')
      if (args[0] === 'show') return JSON.stringify({ version: versioneRemota })
      if (args[0] === 'rev-parse' && args[1] === '--show-toplevel') return sorg
      if (riga === 'npm run pacchetto') { mkdirSync(join(prog, 'installatore/win-unpacked'), { recursive: true }); writeFileSync(join(prog, 'installatore/win-unpacked/Banco.exe'), 'x') }
      if (riga === 'npm run installatore') { mkdirSync(join(prog, 'installatore'), { recursive: true }); writeFileSync(join(prog, 'installatore', `Banco Setup ${versioneRemota}.exe`), 'x') }
      return 'abc'
    }
  }
  return { a, comandi, script, copie, imp, prog }
}

test('stessa versione: niente da fare; senza impostazioni o non installato: saltato', async () => {
  const { a, comandi } = ambiente('0.5.3')
  assert.equal((await preparaInSottofondo(a)).stato, 'uguale'); assert.ok(!comandi.some((c) => c.startsWith('npm')))
  assert.equal((await preparaInSottofondo({ ...a, installato: false })).stato, 'saltato')
  assert.equal((await preparaInSottofondo({ ...a, impostazioni: mkdtempSync(join(tmpdir(), 'vuota-')) })).stato, 'saltato')
})

test('versione nuova: cartella senza installatore, copiata accanto, scambio alla chiusura; la seconda apertura non ricostruisce', async () => {
  const { a, comandi, script, copie, prog } = ambiente('0.6.0')
  const r = await preparaInSottofondo(a)
  assert.equal(r.stato, 'pronto'); if (r.stato !== 'pronto') return
  assert.equal(r.modo, 'cartella'); assert.match(r.percorso, /Programs\\Banco\.nuova$/)
  assert.ok(comandi.includes('git merge --ff-only --quiet origin/main')); assert.ok(comandi.includes('npm run pacchetto')); assert.ok(!comandi.includes('npm run installatore'))
  assert.deepEqual(copie, [[join(prog, 'installatore', 'win-unpacked'), r.percorso]])
  assert.equal(script.length, 1); assert.match(script[0], /Wait-Process -Id 42/); assert.match(script[0], /Move-Item/)
})

test('riaperto prima dello scambio: niente da ricostruire, si rilancia solo lo script per il processo nuovo', async () => {
  const g = ambiente('0.6.0'), casa = mkdtempSync(join(tmpdir(), 'casa-'))
  g.a.eseguibile = join(casa, 'Banco', 'Banco.exe')
  const r = await preparaInSottofondo(g.a); assert.equal(r.stato, 'pronto'); if (r.stato !== 'pronto') return
  mkdirSync(r.percorso, { recursive: true })   // la copia (finta qui) l'avrebbe fatta robocopy
  const n = g.comandi.length
  const r2 = await preparaInSottofondo({ ...g.a, pid: 99 })
  assert.equal(r2.stato, 'pronto'); assert.ok(!g.comandi.slice(n).some((c) => c.startsWith('npm')), 'niente npm la seconda volta')
  assert.equal(g.script.length, 2); assert.match(g.script[1], /Wait-Process -Id 99/)
})

test('senza «pacchetto» o con la cartella non scrivibile: installatore in silenzio alla chiusura, senza riaprire', async () => {
  for (const g of [ambiente('0.6.0', undefined, false), (() => { const x = ambiente('0.6.0'); x.a.scrivibile = () => false; return x })()]) {
    const r = await preparaInSottofondo(g.a)
    assert.equal(r.stato, 'pronto'); if (r.stato !== 'pronto') continue
    assert.equal(r.modo, 'installatore'); assert.match(r.percorso, /Setup 0\.6\.0\.exe$/)
    assert.match(g.script[0], /'\/S'/); assert.doesNotMatch(g.script[0], /riaperto/)
  }
})

test('un errore non ferma niente e non riprova subito; senza rete: saltato', async () => {
  const g = ambiente('0.7.0', 'npm run pacchetto')
  const e1 = await preparaInSottofondo(g.a); assert.equal(e1.stato, 'saltato'); assert.match((e1 as { nota: string }).nota, /non riuscito/)
  const e2 = await preparaInSottofondo(g.a); assert.match((e2 as { nota: string }).nota, /da poco/)
  assert.equal(g.script.length, 0, 'nessuno script se la preparazione non riesce')
  const { a } = ambiente('0.6.0', 'git fetch')
  const r = await preparaInSottofondo(a); assert.equal(r.stato, 'saltato'); assert.match((r as { nota: string }).nota, /rete/)
})

test('lo scambio: aspetta la chiusura, e se il secondo spostamento non riesce rimette la cartella di prima', () => {
  const c = comandoScambio(7, 'C:\\P\\Banco\\Banco.exe', 'C:\\P\\Banco.nuova', 'C:\\r\\aggiornamento.log')
  const r = c.split('\n')
  assert.match(r[0], /^Start-Transcript/); assert.match(r[1], /^Wait-Process -Id 7/)
  assert.match(c, /\$casa = 'C:\\P\\Banco'; \$nuova = 'C:\\P\\Banco\.nuova'; \$vecchia = 'C:\\P\\Banco\.vecchia'/)
  assert.match(c, /Test-Path -LiteralPath \(Join-Path \$nuova 'Banco\.exe'\)/, 'senza la nuova non si tocca niente')
  const primo = r.findIndex((x) => /Move-Item -LiteralPath \$casa -Destination \$vecchia/.test(x)), secondo = r.findIndex((x) => /Move-Item -LiteralPath \$nuova -Destination \$casa/.test(x))
  assert.ok(primo > 0 && secondo > primo)
  assert.match(r[primo], /catch \{ "scambio non riuscito[^}]*exit \}/)
  assert.match(r[secondo], /catch \{ Move-Item -LiteralPath \$vecchia -Destination \$casa/)
  assert.ok(r.some((x) => /Uninstall\*\.exe/.test(x)), 'il disinstallatore resta')
  assert.match(r.at(-1)!, /^Stop-Transcript/)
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


test('nella cartella degli installatori restano solo gli ultimi due', () => {
  const c = mkdtempSync(join(tmpdir(), 'inst-')), d = join(c, 'installatore'); mkdirSync(d)
  for (let i = 1; i <= 4; i++) { const f = join(d, `Banco Setup 0.1.${i}.exe`); writeFileSync(f, 'x'); writeFileSync(f + '.blockmap', 'x'); utimesSync(f, i * 1000, i * 1000) }
  const via = pulisciInstallatori(c)
  assert.equal(via.length, 4); assert.ok(via.every((f) => /0\.1\.[12]\.exe/.test(f)))
})

test('file rigenerati (__pycache__) tracciati e cambiati: si rimettono prima di unire, il resto no', async () => {
  assert.deepEqual(soloRigenerati(['a/__pycache__/x.cpython-313.pyc', 'b\\c.pyc', 'c/stanza.py', 'LEGGIMI.md']), ['a/__pycache__/x.cpython-313.pyc', 'b\\c.pyc'])
  const g = ambiente('0.6.0'), vero = g.a.esegui!
  g.a.esegui = async (c, args, cart, ms) => args[0] === 'ls-files' ? 'm/__pycache__/r.cpython-313.pyc\nm/stanza.py\n' : vero(c, args, cart, ms)
  const r = await preparaInSottofondo(g.a); assert.equal(r.stato, 'pronto')
  const i = g.comandi.indexOf('git checkout -- m/__pycache__/r.cpython-313.pyc'), j = g.comandi.indexOf('git merge --ff-only --quiet origin/main')
  assert.ok(i >= 0 && i < j, 'checkout dei soli rigenerati prima del merge')
})

test('aggiornamento bloccato: l\'esito porta la versione nuova, la finestra la mostra col perché', async () => {
  const g = ambiente('0.7.0', 'git merge')
  const r = await preparaInSottofondo(g.a); assert.equal(r.stato, 'saltato'); assert.equal((r as { nuova?: string }).nuova, '0.7.0')
  const r2 = await preparaInSottofondo(g.a); assert.equal((r2 as { nuova?: string }).nuova, '0.7.0')
  const { a } = ambiente('0.6.0', 'git fetch'); assert.equal(((await preparaInSottofondo(a)) as { nuova?: string }).nuova, undefined, 'senza rete non si sa se c\'è una versione nuova')
  assert.match(codiceAvvisoBloccato('0.7.0', 'Banco', 'guasto finto'), /Banco 0\.7\.0 è uscito ma non si è potuto preparare: guasto finto/)
})
