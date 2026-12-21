// LA STRISCIA DELLE SCHEDE in cima alla finestra del banco: una scheda per tavolo, come un browser. Clic = davanti,
// ✕ o clic con la rotella = chiudi, doppio clic sul nome = rinomina, trascina = cambia ordine, + = tavolo nuovo.
interface Stato { schede: { tavolo: string; nome: string; modelli: string[] }[]; davanti: string }
interface PonteSchede {
  attiva (t: string): Promise<void>; chiudi (t: string): Promise<void>; nuova (): Promise<void>
  rinomina (t: string, n: string): Promise<void>; sposta (t: string, verso: number): Promise<void>
  suStato (f: (x: Stato) => void): void
}
const P = (window as unknown as { schede: PonteSchede }).schede
const nav = document.getElementById('schede')!
let stato: Stato = { schede: [], davanti: '' }
let rinominando = ''
let trascinata = ''

function disegna () {
  nav.replaceChildren(...stato.schede.map((s) => {
    const d = document.createElement('div')
    d.className = 'scheda' + (s.tavolo === stato.davanti ? ' davanti' : '')
    d.setAttribute('role', 'tab'); d.setAttribute('aria-selected', String(s.tavolo === stato.davanti)); d.dataset.t = s.tavolo
    d.draggable = rinominando !== s.tavolo
    d.title = `${s.nome}${s.nome !== s.tavolo ? ' (' + s.tavolo + ')' : ''}\n${s.modelli.length ? s.modelli.join('\n') : 'tavolo vuoto'}\nDoppio clic sul nome per rinominarlo`
    if (rinominando === s.tavolo) {
      const i = document.createElement('input'); i.value = s.nome === s.tavolo ? '' : s.nome; i.placeholder = s.tavolo; i.maxLength = 60
      const fine = (salva: boolean) => { if (!rinominando) return; rinominando = ''; if (salva) void P.rinomina(s.tavolo, i.value); else disegna() }
      i.addEventListener('keydown', (e) => { if (e.key === 'Enter') fine(true); else if (e.key === 'Escape') fine(false) })
      i.addEventListener('blur', () => fine(true))
      d.append(i); queueMicrotask(() => { i.focus(); i.select() })
    } else {
      const n = document.createElement('span'); n.className = 'nome'; n.textContent = s.nome
      d.append(n)
      if (s.nome !== s.tavolo) { const c = document.createElement('span'); c.className = 'cod'; c.textContent = s.tavolo; d.append(c) }
    }
    const x = document.createElement('button'); x.type = 'button'; x.className = 'x'; x.textContent = '✕'; x.title = 'Chiudi la scheda (Ctrl+W); il tavolo resta salvato'
    x.addEventListener('click', (e) => { e.stopPropagation(); void P.chiudi(s.tavolo) })
    d.append(x)
    d.addEventListener('mousedown', (e) => { if (e.button === 0 && !rinominando) void P.attiva(s.tavolo) })
    d.addEventListener('auxclick', (e) => { if (e.button === 1) void P.chiudi(s.tavolo) })
    d.addEventListener('dblclick', (e) => { if ((e.target as HTMLElement).closest('.x')) return; rinominando = s.tavolo; disegna() })
    d.addEventListener('dragstart', () => { trascinata = s.tavolo })
    d.addEventListener('dragover', (e) => { if (trascinata && trascinata !== s.tavolo) { e.preventDefault(); d.classList.add('sopra') } })
    d.addEventListener('dragleave', () => d.classList.remove('sopra'))
    d.addEventListener('drop', async (e) => {
      e.preventDefault(); d.classList.remove('sopra')
      const tt = stato.schede.map((z) => z.tavolo), da = tt.indexOf(trascinata), a = tt.indexOf(s.tavolo), t = trascinata; trascinata = ''
      for (let k = 0; k < Math.abs(a - da); k++) await P.sposta(t, a > da ? 1 : -1)
    })
    return d
  }))
}

P.suStato((x) => { stato = x; if (!x.schede.some((s) => s.tavolo === rinominando)) rinominando = ''; if (!rinominando) disegna() })
document.getElementById('nuova')!.addEventListener('click', () => void P.nuova())
