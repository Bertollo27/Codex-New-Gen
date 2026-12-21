// LE RICETTE A SOLIDI NELLA PAGINA: si scrive (o si incolla) la ricetta, «Prova» dà le misure, «Crea» la costruisce con
// manifold nel programma, la scrive nella libreria e la mette sul tavolo. La stessa cosa Claude la fa dalla porta.
import esempio from '../../esempi/spada.solidi.json' with { type: 'json' }
import { TIPI_LIBRERIA, type Misure } from '../forme/solidi.ts'
import { azione } from './chiamate.ts'
import { $, avvisa, esc } from './stato.ts'
import { TAVOLO, aggiorna } from './tavolo.ts'
import { sfogliaLibreria } from './libreria.ts'

const testo = $('#solTesto') as HTMLTextAreaElement, tipo = $('#solTipo') as HTMLSelectElement
tipo.innerHTML = TIPI_LIBRERIA.map((t) => `<option value="${t}" ${t === 'oggetti-e-armi' ? 'selected' : ''}>${esc(t.replace(/-/g, ' '))}</option>`).join('')
testo.value = localStorage.getItem('solidi.testo') ?? ''
testo.addEventListener('input', () => localStorage.setItem('solidi.testo', testo.value))
$('#solEsempio').addEventListener('click', () => { testo.value = JSON.stringify(esempio, null, 1); localStorage.setItem('solidi.testo', testo.value) })

function leggi () {
  try { return JSON.parse(testo.value) } catch (e) { avvisa(`La ricetta non è un JSON valido: ${(e as Error).message}`, true); return null }
}
const descrivi = (m: Misure) => `${m.pezzi.map((p) => `${esc(p.nome)}: ${p.triangoli} triangoli, ${p.volume_cm3} cm³${p.fori ? `, ${p.fori} fori` : ''}`).join('<br>')}<br>${m.ms} ms`
$('#solProva').addEventListener('click', async () => {
  const r = leggi(); if (!r) return
  const m = await azione<Misure>('solidi.prova', { ricetta: r }); if (m) $('#solEsito').innerHTML = descrivi(m)
})
$('#solCrea').addEventListener('click', async () => {
  const r = leggi(); if (!r) return
  const m = await azione<Misure & { cartella: string }>('solidi.crea', { ricetta: r, tipo: tipo.value, tavolo: TAVOLO }); if (!m) return
  $('#solEsito').innerHTML = `In libreria: ${esc(m.cartella)}<br>${descrivi(m)}`
  avvisa(`«${r.nome}» è sul tavolo e nella libreria`); await aggiorna(true); void sfogliaLibreria()
})
