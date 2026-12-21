// LA STRISCIA DELLE SCHEDE in cima alla finestra di un banco, come un browser. Clic = davanti, ✕ o clic con la
// rotella = chiudi, doppio clic sul nome = rinomina (se il programma lo permette), trascina = cambia ordine, + = nuova.
// Il colore del banco arriva dall'indirizzo (?colore=#rrggbb).
interface Stato { schede: { chiave: string; nome: string; codice: string; dettagli: string[] }[]; davanti: string; rinomina: boolean }
interface PonteSchede {
  attiva (t: string): Promise<void>; chiudi (t: string): Promise<void>; nuova (): Promise<void>
  rinomina (t: string, n: string): Promise<void>; sposta (t: string, verso: number): Promise<void>
  stato (): Promise<Stato>; suStato (f: (x: Stato) => void): void
}
const P = (window as unknown as { schede: PonteSchede }).schede
const nav = document.getElementById('schede')!
const colore = new URLSearchParams(location.search).get('colore')
if (colore && /^#[0-9a-f]{6}$/i.test(colore)) document.documentElement.style.setProperty('--accento', colore)
let stato: Stato = { schede: [], davanti: '', rinomina: false }
let rinominando = ''
let trascinata = ''

function disegna () {
  nav.replaceChildren(...stato.schede.map((s) => {
    const d = document.createElement('div')
    d.className = 'scheda' + (s.chiave === stato.davanti ? ' davanti' : '')
    d.setAttribute('role', 'tab'); d.setAttribute('aria-selected', String(s.chiave === stato.davanti)); d.dataset.t = s.chiave
    d.draggable = rinominando !== s.chiave
    d.title = `${s.nome}${s.codice && s.nome !== s.codice ? ' (' + s.codice + ')' : ''}${s.dettagli.length ? '\n' + s.dettagli.join('\n') : ''}${stato.rinomina ? '\nDoppio clic sul nome per rinominarlo' : ''}`
    if (rinominando === s.chiave) {
      const i = document.createElement('input'); i.value = s.nome === s.chiave ? '' : s.nome; i.placeholder = s.chiave; i.maxLength = 60
      const fine = (salva: boolean) => { if (!rinominando) return; rinominando = ''; if (salva) void P.rinomina(s.chiave, i.value); else disegna() }
      i.addEventListener('keydown', (e) => { if (e.key === 'Enter') fine(true); else if (e.key === 'Escape') fine(false) })
      i.addEventListener('blur', () => fine(true))
      d.append(i); queueMicrotask(() => { i.focus(); i.select() })
    } else {
      const n = document.createElement('span'); n.className = 'nome'; n.textContent = s.nome
      d.append(n)
      if (s.codice && s.nome !== s.codice) { const c = document.createElement('span'); c.className = 'cod'; c.textContent = s.codice; d.append(c) }
    }
    const x = document.createElement('button'); x.type = 'button'; x.className = 'x'; x.textContent = '✕'; x.title = 'Chiudi la scheda (Ctrl+W)'
    // la ✕ chiude al MOUSEDOWN (pc2 21/12: col click non chiudeva mai su Windows): il mousedown sulla scheda la porta
    // davanti, il programma rimanda lo stato e disegna() rifà tutti i nodi prima del mouseup, così il click si perdeva
    x.addEventListener('mousedown', (e) => { if (e.button !== 0) return; e.stopPropagation(); e.preventDefault(); void P.chiudi(s.chiave) })
    d.append(x)
    d.addEventListener('mousedown', (e) => { if (e.button === 0 && !rinominando && !(e.target as HTMLElement).closest('.x')) void P.attiva(s.chiave) })
    d.addEventListener('auxclick', (e) => { if (e.button === 1) void P.chiudi(s.chiave) })
    d.addEventListener('dblclick', (e) => { if (!stato.rinomina || (e.target as HTMLElement).closest('.x')) return; rinominando = s.chiave; disegna() })
    d.addEventListener('dragstart', () => { trascinata = s.chiave })
    d.addEventListener('dragover', (e) => { if (trascinata && trascinata !== s.chiave) { e.preventDefault(); d.classList.add('sopra') } })
    d.addEventListener('dragleave', () => d.classList.remove('sopra'))
    d.addEventListener('drop', async (e) => {
      e.preventDefault(); d.classList.remove('sopra')
      const tt = stato.schede.map((z) => z.chiave), da = tt.indexOf(trascinata), a = tt.indexOf(s.chiave), t = trascinata; trascinata = ''
      for (let k = 0; k < Math.abs(a - da); k++) await P.sposta(t, a > da ? 1 : -1)
    })
    return d
  }))
}

const ricevi = (x: Stato) => { stato = x; if (!x.schede.some((s) => s.chiave === rinominando)) rinominando = ''; if (!rinominando) disegna() }
P.suStato(ricevi)
void P.stato().then(ricevi)
document.getElementById('nuova')!.addEventListener('click', () => void P.nuova())
