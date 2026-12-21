// PELLE E VESTITO DAL RICONOSCITORE nella pagina (cantiere: Nico 20/12 16:33 «un passaggio automatico che metta le
// basi, poi i tool per rifinire»). All'apertura di un modello senza la voce «zone» il programma fa le foto e chiede il
// lavoro al riconoscitore residente; la pagina ripassa ogni 10 s (al massimo 15 minuti). Quando la voce c'è, diventa
// una volta sola tre zone del Colore (pelle, vestito, da decidere); i pezzi del cantiere diventano «Pezzo N» da taggare.
import { byteInTesto, testoInByte } from '../colore/bitset.ts'
import { SOGLIA_COMPLETA, isoleCoperte } from '../colore/completa.ts'
import { zoneDaiPezzi, zoneDalRiconoscitore, type PezziCantiere, type ZonaProposta, type ZoneRiconoscitore } from '../colore/riconoscitore.ts'
import type { StatoCatena } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'
import type { StatoRic } from '../riconoscitore/lavoro.ts'
import type { PannelloColore } from './colore.ts'

type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>
const OGNI = 10_000, GIRI = 90, OGNI_C = 5_000, GIRI_C = 60

export class PannelloRiconoscitore {
  suCatena: (c: StatoCatena[]) => void = () => {}
  private codice: string | null = null
  private giro = 0
  private colore: PannelloColore; private chiama: Chiama; private $: (id: string) => HTMLElement
  private avvisa: (t: string, info?: boolean) => void; private attesa: <T>(t: string, f: () => T) => Promise<T>

  constructor (colore: PannelloColore, chiama: Chiama, $: (id: string) => HTMLElement, avvisa: (t: string, info?: boolean) => void, attesa: <T>(t: string, f: () => T) => Promise<T>) {
    this.colore = colore; this.chiama = chiama; this.$ = $; this.avvisa = avvisa; this.attesa = attesa
    $('bRiprova').addEventListener('click', () => { if (this.codice) void this.avvia(this.codice, true) })
    $('bCompleta').addEventListener('click', () => void this.completa())
  }

  /**
   * 🧠 COMPLETA: la scelta azzurra è il campione; il riconoscitore dice quanto ogni triangolo cade nella cosa intera e
   * le isole dei pattern coperte (≥ 60%) entrano nella scelta. Si ritocca e si registra come ogni scelta.
   */
  private async completa () {
    const codice = this.codice, b = this.$('bCompleta') as HTMLButtonElement
    const c = codice && this.colore.perCompleta()
    if (!codice || !c) return
    if (!c.fam) { this.avvisa('Prima «🧩 Cerca i pattern»: le isole da aggiungere sono quelle dei pattern.'); return }
    let n = 0; for (let t = 0; t < c.scelta.length; t++) n += c.scelta[t]
    if (!n) { this.avvisa('La scelta azzurra è vuota: scegli prima un pezzo della cosa (es. un pezzo di mantello).'); return }
    b.disabled = true
    try {
      const r = await this.chiama(() => window.banco.completa(codice, byteInTesto(c.scelta)), 'Foto e campione per il riconoscitore…')
      if (!r) return
      this.avvisa(`Il riconoscitore sta ritagliando la cosa intera (campione: ${r.campione.toLocaleString('it')} triangoli)…`, true)
      for (let i = 0; i < GIRI_C; i++) {
        await new Promise((ok) => setTimeout(ok, OGNI_C))
        if (codice !== this.codice) return
        const e = await this.chiama(() => window.banco.esitoCompleta(codice, r.lavoro))
        if (!e) return   // errore: l'ha già detto chiama
        if (!e.copertura) continue
        // le isole si calcolano sulla scelta e le famiglie di adesso (Nico può aver ritoccato nel frattempo)
        const ora = this.colore.perCompleta()
        if (!ora?.fam) return
        const cop = testoInByte(e.copertura, ora.s.nt)
        const x = await this.attesa('Le isole dei pattern coperte…', () => isoleCoperte(ora.s, ora.fam!, ora.scelta, cop))
        if (!x.n) { this.avvisa('Completa: nessuna isola di pattern in più cade nella cosa. Prova con un campione più grande.', true); return }
        this.colore.aggiungiAScelta(x.facce, { azione: 'completa', soglia: SOGLIA_COMPLETA, isole: x.isole, triangoli: x.n, lavoro: r.lavoro })
        this.avvisa(`Completato: ${x.isole} isole di altri pattern nella scelta (${x.n.toLocaleString('it')} triangoli). Controlla, togli con 🧽 e «✓ Registra».`, true)
        return
      }
      this.avvisa('Il riconoscitore non ha completato in 5 minuti: è acceso?')
    } finally { b.disabled = false }
  }

  private stato (testo: string, riprova = false) { this.$('statoRic').textContent = testo; this.$('bRiprova').hidden = !riprova }

  /** Il modello aperto: le voci già nel fascicolo diventano zone, se no parte il giro del riconoscitore. */
  async apri (codice: string, c: StatoCatena[]) {
    this.codice = codice; this.giro++
    const st = (v: string) => c.find((x) => x.voce === v)?.stato ?? 'manca'
    if (st('pezzi') !== 'manca') await this.daPezzi(codice)
    if (st('zone') !== 'manca') { this.stato(''); await this.daZone(codice); return }
    await this.avvia(codice, true)
  }

  /** Foto e lavoro (avvia), poi ripassa finché il riconoscitore non ha risposto. */
  private async avvia (codice: string, avvia: boolean) {
    const g = ++this.giro
    this.stato(avvia ? 'Pelle e vestito: preparo le foto per il riconoscitore…' : '')
    for (let i = 0; i <= GIRI; i++) {
      if (i) await new Promise((ok) => setTimeout(ok, OGNI))
      if (g !== this.giro || codice !== this.codice) return
      const r = await this.chiama<StatoRic>(() => window.banco.pelleVestito(codice, avvia && i === 0), 'Foto del modello per il riconoscitore…')
      if (g !== this.giro || codice !== this.codice) return
      if (!r) { this.stato('Pelle e vestito: fermo.', true); return }
      this.suCatena(r.catena)
      if (r.stato === 'fatto') { this.stato(''); await this.daZone(codice); return }
      this.stato(`Pelle e vestito: ${r.nota ?? 'il riconoscitore lavora'}… (${Math.round(i * OGNI / 60000)} min)`)
    }
    this.stato('Pelle e vestito: il riconoscitore non ha risposto in 15 minuti. È acceso?', true)
  }

  private async daZone (codice: string) {
    const z = await this.chiama(() => window.banco.azione<{ dati: ZoneRiconoscitore }>('banco.leggi', { codice, voce: 'zone' }))
    if (!z || codice !== this.codice) return
    // una volta sola: anche se Nico le toglie o le unisce ad altre, non tornano (il fascicolo ricorda l'impronta del lavoro)
    const d = z.dati, chiave = `riconoscitore:${d.impronta}`
    if (this.colore.applicata(chiave)) return
    const fatte = await this.metti(chiave, 'Pelle e vestito: le zone del riconoscitore…', d.lab, d.facce, (s, lab) => zoneDalRiconoscitore(s, lab, d))
    if (fatte == null) return
    this.avvisa(`Dal riconoscitore: ${fatte.join(', ')}. I triangoli che nessuna foto ha visto prendono la zona dei vicini. Rifiniscile coi tool.`, true)
  }

  private async daPezzi (codice: string) {
    const z = await this.chiama(() => window.banco.azione<{ dati: PezziCantiere }>('banco.leggi', { codice, voce: 'pezzi' }))
    if (!z || codice !== this.codice || this.colore.applicata('pezzi')) return
    const d = z.dati
    if (!Number.isInteger(d?.n) || d.n < 1 || d.n > 250 || typeof d.lab !== 'string') { this.avvisa('I pezzi del cantiere sono in una forma sconosciuta: non li carico.'); return }
    const fatte = await this.metti('pezzi', 'I pezzi del cantiere…', d.lab, null, (s, lab) => zoneDaiPezzi(s, lab, d))
    if (fatte != null) this.avvisa(`${fatte.length} pezzi dal cantiere, da taggare: nome, materiale, ⊕ per unire, pennello e gomma per ritoccare.`, true)
  }

  /** Etichette (un byte per triangolo) → zone del Colore. null se non corrispondono al modello. */
  private async metti (chiave: string, attesa: string, lab64: string, n: number | null, fai: (s: NonNullable<ReturnType<PannelloColore['prepara']>>, lab: Uint8Array) => ZonaProposta[]) {
    const zone = await this.attesa(attesa, () => {
      const s = this.colore.prepara(); if (!s) return null
      let lab: Uint8Array
      try { lab = testoInByte(lab64, n ?? s.nt) } catch { return null }
      return lab.length === s.nt ? fai(s, lab) : null
    })
    if (!zone) { this.avvisa('Le etichette del riconoscitore non corrispondono a questo modello (numero di triangoli diverso).'); return null }
    this.colore.applica(chiave, zone)
    return zone.map((q) => q.nome.replace(' (riconoscitore)', '').toLowerCase())
  }
}
