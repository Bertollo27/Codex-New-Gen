// LA COLONNA DELLA LIBRERIA: le radici (libreria dei modelli su D:, altre cartelle, effetti d'esempio), le cartelle
// con modelli o effetti, e i loro file. Clic su un file = va sul tavolo. Passando sopra una cartella si vede
// l'anteprima, se il banco di scultura l'ha già fatta. Le cartelle aperte si ricordano.
import { azione, esc, TAVOLO } from './chiamate.ts'
import type { Sfogliata } from './forme.ts'

const box = document.querySelector<HTMLElement>('#libreria')!
const cerca = document.querySelector<HTMLInputElement>('#cerca')!
const img = document.querySelector<HTMLImageElement>('#anteprima')!
const CHIAVE = 'movimenti.libreria.aperte'
let dati: Sfogliata | null = null
// le cartelle aperte e le radici chiuse (le radici partono aperte)
const aperte = new Set<string>((() => { try { return JSON.parse(localStorage.getItem(CHIAVE) || '[]') as string[] } catch { return [] } })())
const aperta = (k: string) => k.startsWith('r') ? !aperte.has(`-${k}`) : aperte.has(k)
const anteprime = new Map<string, string | null>()

export async function carica (dopoMetti: () => void) {
  dati = await azione<Sfogliata>('libreria.sfoglia')
  disegna()
  box.onclick = async (ev) => {
    const b = (ev.target as HTMLElement).closest<HTMLButtonElement>('button.file'); if (!b) return
    const r = await azione('libreria.metti', { tavolo: TAVOLO, radice: Number(b.dataset.r), cartella: b.dataset.c, nome: b.dataset.f })
    if (r) dopoMetti()
  }
  box.addEventListener('toggle', (ev) => {
    const d = ev.target as HTMLDetailsElement; if (!d.dataset.k) return
    const k = d.dataset.k, radice = k.startsWith('r')
    if (d.open === !radice) aperte.add(radice ? `-${k}` : k); else aperte.delete(radice ? `-${k}` : k)
    localStorage.setItem(CHIAVE, JSON.stringify([...aperte]))
  }, true)
  box.addEventListener('mouseover', (ev) => { const s = (ev.target as HTMLElement).closest<HTMLElement>('[data-ant]'); if (s) void mostra(s) })
  box.addEventListener('mouseleave', () => { img.hidden = true })
}
cerca.addEventListener('input', () => disegna())

function disegna () {
  if (!dati) return
  const q = cerca.value.trim().toLowerCase()
  box.innerHTML = dati.radici.map((r, i) => {
    const voci = dati!.voci.filter((v) => v.radice === i && (!q || v.nome.toLowerCase().includes(q) || v.file.some((f) => f.nome.toLowerCase().includes(q))))
    const k = `r${i}`
    if (!r.esiste) return `<details class="radice manca"><summary title="${esc(r.cartella)}">${esc(r.nome)} · non c'è</summary></details>`
    return `<details class="radice" data-k="${k}" ${aperta(k) || q ? 'open' : ''}><summary title="${esc(r.cartella)}">${esc(r.nome)} <span class="tipo">${voci.length}</span></summary>${
      voci.map((v) => {
        const kv = `${i}:${v.cartella}`
        const bottoni = v.file.map((f) => `<button type="button" class="file" data-r="${i}" data-c="${esc(v.cartella)}" data-f="${esc(f.nome)}" title="Metti sul tavolo: ${esc(f.nome)}">${esc(f.nome)}<span class="tipo">${f.tipo === 'effetto' ? 'effetto' : ''}</span></button>`).join('')
        if (!v.cartella) return bottoni                      // i file sciolti nella radice stessa: senza cartella
        return `<details class="voce" data-k="${esc(kv)}" ${aperta(kv) || q ? 'open' : ''}><summary ${v.anteprima ? `data-ant="${esc(kv)}"` : ''}>${esc(v.nome)}</summary>${bottoni}</details>`
      }).join('')
    }</details>`
  }).join('') + (dati.troncata ? '<p class="tipo">La libreria è molto grande: si vedono solo le prime 4000 cartelle.</p>' : '')
}

async function mostra (s: HTMLElement) {
  const kv = s.dataset.ant!, [r, ...c] = kv.split(':')
  if (!anteprime.has(kv)) {
    anteprime.set(kv, null)
    const b = await azione<Uint8Array | null>('libreria.anteprima', { radice: Number(r), cartella: c.join(':') })
    anteprime.set(kv, b ? URL.createObjectURL(new Blob([b as BlobPart], { type: 'image/webp' })) : null)
  }
  const u = anteprime.get(kv); if (!u) return
  img.src = u; img.style.top = Math.min(innerHeight - 220, s.getBoundingClientRect().top) + 'px'; img.hidden = false
}
