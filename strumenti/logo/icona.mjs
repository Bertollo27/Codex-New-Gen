// Dal logo scelto (SVG) all'icona di Windows: strumenti/avvio/ng.ico (256, 64, 48, 32, 24, 16 px) e client/public/logo.svg.
// Uso: node strumenti/logo/icona.mjs A   (serve Playwright col suo Chromium e Python con Pillow)
import { createRequire } from 'node:module'
import { readFileSync, copyFileSync, mkdtempSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { tmpdir } from 'node:os'
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const { chromium } = createRequire(import.meta.url)('playwright')
const qui = dirname(fileURLToPath(import.meta.url)), radice = join(qui, '..', '..')
const lettera = (process.argv[2] ?? 'A').toUpperCase()
const svg = readFileSync(join(qui, `logo-${lettera}.svg`), 'utf8')
const tmp = mkdtempSync(join(tmpdir(), 'ng-ico-'))
const misure = [256, 64, 48, 32, 24, 16]
const b = await chromium.launch(), p = await b.newPage()
for (const m of misure) {
  await p.setViewportSize({ width: m, height: m })
  await p.setContent(`<body style="margin:0;background:transparent"><img src="data:image/svg+xml;base64,${Buffer.from(svg).toString('base64')}" width="${m}" height="${m}"></body>`)
  await p.screenshot({ path: join(tmp, `${m}.png`), omitBackground: true })
}
await b.close()
execFileSync('python3', ['-c', `
import sys
from PIL import Image
t=sys.argv[1]; m=[int(x) for x in sys.argv[3:]]
im=[Image.open(f"{t}/{x}.png").convert("RGBA") for x in m]
im[0].save(sys.argv[2], format="ICO", sizes=[(x,x) for x in m], append_images=im[1:])
`, tmp, join(radice, 'strumenti', 'avvio', 'ng.ico'), ...misure.map(String)], { stdio: 'inherit' })
copyFileSync(join(qui, `logo-${lettera}.svg`), join(radice, 'client', 'public', 'logo.svg'))
console.log(`Icona fatta col logo ${lettera}: strumenti/avvio/ng.ico e client/public/logo.svg`)
