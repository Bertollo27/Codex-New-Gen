// L'ELENCO DEI PEZZI a sinistra dello spezzato (Nico 24/12: «a sx al posto dell'omino mettiamo la lista di tutti i
// pezzi separati, selezionando un pezzo si spegne il suo spezzato e si accende sul modello»). In cima i gruppi salvati,
// sotto i pezzi liberi dall'alto in basso del modello. Clic = accendi o spegni; il mouse sopra una riga mette in luce
// il pezzo nella vista (e viceversa). Solo disegno: le decisioni le prende il pannello del colore.

export interface RigaPezzo { id: string; nome: string; n: number; acceso: boolean }
/** un gruppo; quello aperto porta i suoi pezzi, che si vedono sotto di lui (e solo lì: Nico 24/12 16:06) */
export interface RigaGruppo { id: string; nome: string; pezzi: number; aperto: boolean; figli?: RigaPezzo[] }

export class ElencoPezzi {
  /** clic su un pezzo libero (o del gruppo aperto) */
  suPezzo: (id: string) => void = () => {}
  /** clic su un gruppo salvato: si apre (i suoi pezzi tornano al posto) o, se è aperto, si chiude */
  suGruppo: (id: string) => void = () => {}
  /** ✕ su un gruppo: si scioglie, i pezzi restano */
  suSciogli: (id: string) => void = () => {}
  /** il mouse entra (chiave dell'unità) o esce (null) da una riga */
  suSopra: (unita: string | null) => void = () => {}
  private $: (id: string) => HTMLElement
  private cerca = ''

  constructor ($: (id: string) => HTMLElement) {
    this.$ = $
    const c = $('cercaPezzi') as HTMLInputElement
    c.addEventListener('input', () => { this.cerca = c.value.trim().toLowerCase(); this.filtra() })
  }

  disegna (gruppi: RigaGruppo[], pezzi: RigaPezzo[], unitaDi: (id: string) => string) {
    const $ = this.$
    $('contaPezzi').textContent = `${pezzi.length + gruppi.reduce((s, g) => s + g.pezzi, 0)}`
    $('rigaCercaPezzi').hidden = pezzi.length + gruppi.length < 12
    $('titoloGruppi').hidden = !gruppi.length
    $('gruppiLista').replaceChildren(...gruppi.flatMap((g) => {
      const li = this.riga(g.id, g.nome, `${g.pezzi} pezzi`, g.aperto, () => this.suGruppo(g.id), g.aperto ? 'Gruppo aperto: clic per chiuderlo' : 'Clic: apri il gruppo (si vedono i suoi pezzi, che tornano al loro posto)')
      li.classList.add('gruppo')
      const x = document.createElement('button'); x.type = 'button'; x.className = 'via'; x.textContent = '✕'; x.title = 'Sciogli il gruppo (i pezzi restano)'
      x.addEventListener('click', (e) => { e.stopPropagation(); this.suSciogli(g.id) })
      li.append(x)
      // i pezzi del gruppo aperto, rientrati sotto di lui: un clic ne toglie uno (torna fra i pezzi liberi)
      const figli = (g.figli ?? []).map((p) => { const f = this.riga(p.id, p.nome, p.n.toLocaleString('it'), p.acceso, () => this.suPezzo(p.id), 'Nel gruppo: clic per toglierlo (torna fra i pezzi liberi)'); f.classList.add('figlio'); return f })
      return [li, ...figli]
    }))
    $('pezziLista').replaceChildren(...pezzi.map((p) => this.riga(p.id, p.nome, p.n.toLocaleString('it'), p.acceso, () => this.suPezzo(p.id), p.acceso ? 'Acceso, al suo posto: clic per staccarlo' : 'Clic: torna al suo posto sulla sagoma', unitaDi(p.id))))
    if (!pezzi.length && !gruppi.length) { const li = document.createElement('li'); li.className = 'tenue vuoto'; li.textContent = 'Nessun pezzo: serve la scansione a pezzi.'; $('pezziLista').append(li) }
    this.filtra()
  }

  /** La riga dell'unità in luce (dalla vista): si vede e si porta in vista nell'elenco. */
  evidenzia (unita: string | null) {
    for (const li of this.$('listaPezzi').querySelectorAll<HTMLElement>('li[data-unita]')) {
      const si = li.dataset.unita === unita; li.classList.toggle('sopra', si)
      if (si) li.scrollIntoView({ block: 'nearest' })
    }
  }

  private riga (id: string, nome: string, nota: string, acceso: boolean, clic: () => void, titolo: string, unita = id) {
    const li = document.createElement('li'); li.dataset.unita = unita; li.dataset.id = id; li.title = titolo; li.tabIndex = 0
    li.classList.toggle('acceso', acceso)
    const pallino = document.createElement('i'), t = document.createElement('span'), n = document.createElement('small')
    t.textContent = nome; n.textContent = nota
    li.append(pallino, t, n)
    li.addEventListener('click', clic)
    li.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); clic() } })
    li.addEventListener('mouseenter', () => this.suSopra(unita)); li.addEventListener('mouseleave', () => this.suSopra(null))
    return li
  }

  private filtra () {
    for (const li of this.$('listaPezzi').querySelectorAll<HTMLElement>('li[data-unita]')) li.hidden = !!this.cerca && !(li.textContent ?? '').toLowerCase().includes(this.cerca)
  }
}
