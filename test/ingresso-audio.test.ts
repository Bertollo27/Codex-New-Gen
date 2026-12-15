// L'Ingresso audio: scrematura grossa, proposta brano/effetto, decisioni (tieni come brano o effetto, scarta, rimetti).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { execFileSync } from 'node:child_process'
import { esegui } from '../server/azioni/indice.ts'
import { chiudiLibrerie } from '../server/librerie/anagrafe.ts'
import { proposta } from '../server/librerie/ingresso-audio.ts'
import type { IngressoAudio } from '../condiviso/tipi.ts'

test('ingresso audio: scrematura, ascolto, tieni come brano o effetto, scarta col motivo nel censimento', async () => {
  const radice = mkdtempSync(join(tmpdir(), 'ng-ingresso-'))
  const sorgente = join(radice, 'vecchio'); mkdirSync(sorgente)
  const suono = (nome: string, filtro: string, durata: number) => execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', `${filtro}:duration=${durata}`, '-af', 'volume=-14dB', '-ar', '44100', join(sorgente, nome)])
  suono('porta.wav', 'sine=frequency=330', 1)
  suono('tema-taverna.wav', 'sine=frequency=440', 2)
  suono('porta-copia.wav', 'sine=frequency=330', 1)       // stesso contenuto della porta: doppione
  execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', '1', join(sorgente, 'muto.wav')])
  suono('nc.wav', 'sine=frequency=550', 1)
  writeFileSync(join(sorgente, 'voci.json'), JSON.stringify([
    { file: 'porta.wav', titolo: 'Porta che cigola', autore: 'Mario', licenza: 'CC0', tag: ['door', 'creak'], id: 's_porta' },
    { file: 'tema-taverna.wav', titolo: 'Tema della taverna', autore: 'Kevin MacLeod', licenza: 'CC BY 4.0', tag: ['tavern', 'medieval'], id: 's_tema' },
    { file: 'porta-copia.wav', titolo: 'Porta 2', autore: 'Mario', licenza: 'CC0', id: 's_porta2' },
    { file: 'muto.wav', titolo: 'Muto', autore: 'X', licenza: 'CC0', id: 's_muto' },
    { file: 'nc.wav', titolo: 'Non commerciale', autore: 'Y', licenza: 'CC BY-NC 4.0', id: 's_nc' },
  ]))
  const dati = join(radice, 'dati')
  const uscita = execFileSync(process.execPath, ['--no-warnings', 'strumenti/librerie/ingresso-audio.ts', dati, `voci:${join(sorgente, 'voci.json')}`], { encoding: 'utf8' })
  assert.match(uscita, /Da ascoltare: 2 \(1 brani, 1 effetti\)/)
  const ctx = { dati, chiaveCassaforte: join(radice, 'fuori', 'chiave') }
  const fai = async <T>(nome: string, x: unknown = null) => await esegui(ctx, nome, x) as T
  try {
    let x = await fai<IngressoAudio>('ingresso.leggi')
    assert.deepEqual(x.daAscoltare.map((v) => [v.titolo, v.proposta]), [['Porta che cigola', 'effetto'], ['Tema della taverna', 'brano']])
    assert.deepEqual(Object.keys(x.perMotivo).sort(), ['doppione di', 'licenza non ammessa', 'solo silenzio'])
    assert.ok(!('file' in x.daAscoltare[0]), 'il percorso del file non esce verso la pagina')
    const tema = x.daAscoltare[1].id, porta = x.daAscoltare[0].id
    x = await fai<IngressoAudio>('ingresso.decidi', { id: tema, come: 'brano' })
    const d = x.decise.find((v) => v.id === tema)!
    assert.match(d.decisione!.codice!, /^br-/)
    x = await fai<IngressoAudio>('ingresso.decidi', { id: porta, come: 'scarta', motivo: 'qualità bassa' })
    assert.equal(x.daAscoltare.length, 0)
    const c = await fai<{ voci: { nome: string; motivo: string }[] }>('asset.censimento', {})
    assert.ok(c.voci.some((v) => v.nome === 'Porta che cigola' && v.motivo === 'qualità bassa'))
    // rimessa in ascolto e tenuta come effetto
    x = await fai<IngressoAudio>('ingresso.decidi', { id: porta, come: 'rimetti' })
    // i tag proposti dalla filiera arrivano alla pagina; quelli scelti da Nico (solo dalla lista chiusa) sostituiscono la proposta
    assert.deepEqual(x.daAscoltare[0].tagProposti.effetto, [{ tag: 'porte', sicurezza: 90 }, { tag: 'cigolio', sicurezza: 90 }])
    assert.ok(x.faccette.effetto.luogo.includes('porto'))
    await assert.rejects(() => fai('ingresso.decidi', { id: porta, come: 'effetto', tag: ['porte', 'astronave'] }), /fuori dalla lista/)
    x = await fai<IngressoAudio>('ingresso.decidi', { id: porta, come: 'effetto', tag: ['porte', 'legno', 'castello'] })
    const es = x.decise.find((v) => v.id === porta)!.decisione!.codice!
    assert.match(es, /^es-/)
    const el = await fai<{ codice: string; tag: string[]; cartella: string }[]>('asset.elenco', { libreria: 'effetti-sonori' })
    const asset = el.find((y) => y.codice === es)!
    assert.deepEqual(asset.tag.slice().sort(), ['castello', 'legno', 'porte'])
    assert.match(asset.cartella, /porte/)
    // la filiera automatica ha girato lo stesso: la revisione sta scritta sopra il suo esito
    const passi = await fai<{ passo: string; righe: string[] }[]>('asset.filiera', { codice: es })
    const righe = passi.find((p) => p.passo === 'tag')!.righe.join(' | ')
    assert.match(righe, /porte 90%/)
    assert.match(righe, /revisione: confermati porte · tolti cigolio · aggiunti legno, castello/)
    await assert.rejects(() => fai('ingresso.decidi', { id: porta, come: 'brano' }), /già stato deciso/)
  } finally { chiudiLibrerie(); rmSync(radice, { recursive: true, force: true }) }
})

test('ingresso audio: un sottofondo lungo con la sua categoria si propone come effetto, la musica come brano', () => {
  assert.equal(proposta({ titolo: 'gabbiani · harbour', tag: ['gabbiani'], categoria: 'ambiente' }, 134), 'effetto')
  assert.equal(proposta({ titolo: 'Celtic Impulse', tag: ['music'], categoria: 'musica' }, 150), 'brano')
  assert.equal(proposta({ titolo: 'registrazione', tag: [], categoria: null }, 134), 'brano')
})
