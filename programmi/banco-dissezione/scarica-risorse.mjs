// Scarica in risorse/ i file grandi di risorse.json, alla fonte, e controlla l'impronta. Se il file c'è già e torna,
// non scarica nulla. Un file con l'impronta sbagliata non resta sul disco.
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'

const { file } = JSON.parse(readFileSync('risorse.json', 'utf8'))
const impronta = (b) => createHash('sha256').update(b).digest('hex')
mkdirSync('risorse', { recursive: true })
for (const f of file) {
  const dove = `risorse/${f.nome}`
  if (existsSync(dove) && impronta(readFileSync(dove)) === f.sha256) { console.log(`${f.nome}: già presente`); continue }
  console.log(`${f.nome}: scarico da ${f.url}`)
  const r = await fetch(f.url)
  if (!r.ok) throw new Error(`${f.nome}: risposta ${r.status}`)
  const b = Buffer.from(await r.arrayBuffer())
  if (impronta(b) !== f.sha256) { rmSync(dove, { force: true }); throw new Error(`${f.nome}: impronta diversa da quella attesa, file scartato`) }
  writeFileSync(dove + '.tmp', b); renameSync(dove + '.tmp', dove)
  console.log(`${f.nome}: ok (${(b.length / 1048576).toFixed(1)} MB)`)
}
