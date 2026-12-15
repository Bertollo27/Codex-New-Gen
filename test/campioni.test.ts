// La filiera dei campioni degli strumenti: intonazione rispetto alla nota, volume fra le note, bocciate che restano tali.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, existsSync, rmSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { execFileSync } from 'node:child_process'
import { accogliStrumento, fondamentale } from '../server/librerie/campioni.ts'
import { chiudiLibrerie, elenco, librerie } from '../server/librerie/anagrafe.ts'
import type { Credito } from '../condiviso/tipi.ts'

test('la fondamentale di una sinusoide si legge al centesimo', () => {
  const sr = 22050, x = new Float32Array(8000)
  for (let i = 0; i < x.length; i++) x[i] = Math.sin(2 * Math.PI * 220 * i / sr) * 0.5
  const hz = fondamentale(x, sr)!
  assert.ok(Math.abs(1200 * Math.log2(hz / 220)) < 5, `${hz} Hz`)
})

test('le note di uno strumento passano dalla filiera: stonata, volume diverso, bocciata che resta bocciata', async () => {
  const radice = mkdtempSync(join(tmpdir(), 'ng-campioni-'))
  const pacchetto = join(radice, 'librerie', 'Pacchetto'); mkdirSync(pacchetto, { recursive: true })
  const sine = (nome: string, hz: number, db: number) => {
    const f = join(pacchetto, `${nome}.wav`)
    execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', `sine=frequency=${hz}:duration=1`, '-af', `volume=${db}dB`, '-ar', '44100', f])
    return f
  }
  const credito = (id: string): Credito => ({ autore: 'Autore', titolo: `violin-sus · ${id}`, fonte: 'https://example.org', licenza: 'CC0', urlLicenza: '', servizio: 'Librerie scaricate', id: `Pacchetto/${id}.wav`, modificato: false })
  const nota = (id: string, n: number, hz: number, db: number, bocciata = false) => ({ file: sine(id, hz, db), nota: n, credito: credito(id), bocciata, pacchetto: 'Pacchetto', sfz: 'violin-sus' })
  const dati = join(radice, 'dati')
  try {
    const note = [
      nota('a4', 69, 440, -14),            // giusta
      nota('b4', 71, 493.88, -14),         // giusta
      nota('c5', 72, 554.37, -14),         // stonata: suona un Do# invece del Do
      nota('d5', 74, 587.33, -40),         // troppo piano rispetto alle altre
      nota('e5', 76, 659.26, -14, true),   // era già bocciata
    ]
    const r = await accogliStrumento(dati, { nome: 'Violino', famiglia: 'archi' }, note)
    const di = (n: number) => r.find((x) => x.nota === n)!
    assert.equal(r.length, 5)
    assert.equal(di(69).passi[1].esito, 'ok', di(69).passi[1].righe.join(' | '))
    assert.ok(di(69).passi[1].righe.some((x) => /intonata/.test(x)))
    assert.equal(di(72).passi[1].esito, 'no'); assert.ok(di(72).passi[1].righe.some((x) => /stonata/.test(x)))
    assert.notEqual(di(74).passi[1].esito, 'ok'); assert.ok(di(74).passi[1].righe.some((x) => /rispetto alle note vicine/.test(x)))
    assert.equal(di(76).asset.revisione.stato, 'bocciato')
    assert.equal(`${di(69).asset.cartella}/${di(69).asset.nome}`, 'campioni/violino/la4')
    assert.match(di(69).asset.codice, /^ca-[0-9A-Z]{4}$/)
    assert.ok(di(69).asset.tag.includes('archi') && di(69).asset.tag.includes('tenuto'))
    assert.ok(existsSync(join(dati, 'librerie', 'campioni', 'violino', 'la4.wav')))
    assert.ok(existsSync(join(dati, 'librerie', 'campioni', 'violino', 'la4.filiera.json')))
    assert.ok(di(76).passi[1].righe.some((x) => /già bocciata/.test(x)), 'una bocciata non si analizza')
    // si può rilanciare: le note già passate si saltano; con rifai si rimisurano, il codice resta
    assert.equal((await accogliStrumento(dati, { nome: 'Violino', famiglia: 'archi' }, note)).length, 0)
    const rifatte = await accogliStrumento(dati, { nome: 'Violino', famiglia: 'archi' }, note, true)
    assert.equal(rifatte.find((x) => x.nota === 69)!.asset.codice, di(69).asset.codice)
    assert.equal(elenco(librerie(dati), { libreria: 'campioni' }).length, 4)
    // lo stesso file in un altro strumento è un altro asset (il clavicembalo che era finito nell'Arpa)
    const altro = await accogliStrumento(dati, { nome: 'Viola', famiglia: 'archi' }, [note[0]])
    assert.equal(altro.length, 1); assert.equal(altro[0].asset.cartella, 'campioni/viola')
    // un'ottava sotto (l'armonico che la misura prende nelle note basse) non è una stonatura
    const ottava = await accogliStrumento(dati, { nome: 'Violoncello', famiglia: 'archi' }, [nota('a3', 57, 440, -14)])
    assert.equal(ottava[0].passi[1].esito, 'ok', ottava[0].passi[1].righe.join(' | '))
    // le campane non si misurano in altezza
    const campane = await accogliStrumento(dati, { nome: 'Campane tubolari', famiglia: 'percussioni' }, [nota('c5b', 72, 554.37, -14)])
    assert.ok(campane[0].passi[1].righe.some((x) => /altezza non misurata/.test(x)))
  } finally { chiudiLibrerie(); rmSync(radice, { recursive: true, force: true }) }
})
