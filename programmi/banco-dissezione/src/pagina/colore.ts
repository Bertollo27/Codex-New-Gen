// IL PANNELLO DELLA FASE COLORE (cantiere: Nico 20/12 02:57-04:06, 23:49): si sceglie un colore (i punti simili si
// illuminano), si ritocca con pennello e gomma, si registra la zona con nome e materiale. Le zone si accendono,
// nascondono, uniscono, riprendono e tolgono; si salvano da sole nel fascicolo (voce «colore»). «🔳 Fino ai margini» e
// «〰 Linea» lavorano sui margini (famiglie di pattern, salti di colore, pieghe), che fermano anche «💧 Cola». I conti
// stanno in src/colore/ (funzioni pure); qui gesti e disegno.
import { Esploso } from './esploso.ts'
import { ElencoPezzi } from './pezzi.ts'
import { doveAggiungere } from '../colore/gruppi.ts'
import { byteInTesto, impacchetta, spacchetta } from '../colore/bitset.ts'
import { CORPI, GRUPPI, MATERIALI, nomeCorpo, type Gruppo, type Materiale, type Passo, type PiegheSalvate, type ZonaColore, type ZoneColore } from '../colore/forme.ts'
import { finoAiMargini, linea } from '../colore/margini.ts'
import { cssLab, labInRgb, type Lab } from '../colore/lab.ts'
import { conta, facceDa, indiceSpaziale, pennellaVeloce, perColore, puntiDa, triangoliDiPunto, type IndiceSpaziale } from '../colore/selezione.ts'
import type { Insieme } from '../colore/forme.ts'
import { tagliaInScatola } from '../colore/solco.ts'
import { labPerPunto, salda, type Superficie } from '../colore/superficie.ts'
import { misure, REGOLE_MICROPEZZI, unisciMicropezzi, viciniPerLato, type RegoleMicropezzi } from '../colore/micropezzi.ts'
import { pezzoIntatto } from '../colore/rifai.ts'
import type { StatoCatena } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'
import { coloriAngoli } from './colori.ts'
import { MarginiPagina } from './margini.ts'
import type { StratiColore } from './vista-colore.ts'
import type { ModoVista, Vista3d } from './vista3d.ts'
import type { PezzoLivelli } from './livelli.ts'
import { eAnnulla, eRipeti } from './tasti.ts'
import { Cronologia } from '../../../comune/src/pagina/cronologia.ts'

const INFO: Record<Strumento, string> = {
  scegli: '',
  colore: 'Clic su un punto del modello: prende il suo colore e accende i punti simili.',
  margini: 'Clic dentro una zona: si allarga fino ai margini (e finché il colore resta entro il raggio).',
  linea: 'Clic vicino a una linea di margine: la prende tutta.',
  pennello: 'Trascina sul modello.', gomma: 'Trascina sul modello.',
  vicino: 'Trascina sul pezzo vicino (arancio); col pennello un po’ del pezzo (azzurro); poi «✂ Nel solco».',
}

export const COLORE_MATERIALE: Record<Materiale, number> = {
  'da taggare': 0xd9d9d9, metallo: 0xd2b04c, armatura: 0x6f7f95, legno: 0x9c6b3e, osso: 0xe8dcc0, tessuto: 0x8e4fb0, cuoio: 0x8a5a33,
  pelle: 0xe3a98c, capelli: 0x3a2a22, pietra: 0x8d8f91, gemma: 0x2ec2b3, altro: 0x9aa39a,
}
/** i colori dei pezzi nella revisione di una zona del corpo: vicini e diversi, chiari sopra l'argilla */
const CHIAVE_SCHERMATA = 'banco.schermataPezzi'
export type Schermata = 'pezzi' | 'strumenti'
const COLORI_PEZZI = [0xe07a5f, 0x81b29a, 0x7cc4ff, 0xc59cf0, 0xf2cc8f, 0x5fb3b3, 0xe76f9a, 0xb8d86b, 0x9a8cff, 0xffa94d]
const esa = (c: number) => `#${c.toString(16).padStart(6, '0')}`
type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>
type Zona = ZonaColore & { f: Uint8Array }
type Strumento = 'scegli' | 'colore' | 'margini' | 'linea' | 'pennello' | 'gomma' | 'vicino'
const NOMI_SCELTA: Record<string, string> = { pennello: 'Pennellata', gomma: 'Gomma', vicino: '✂ Vicino', svuota: 'Svuota', fetta: '✂ Fetta', proposta: 'Proposta', riprendi: 'Ripresa', nelSolco: '✂ Nel solco' }
const A_CLIC: Strumento[] = ['scegli', 'colore', 'margini', 'linea']

export class PannelloColore {
  private sup: Superficie | null = null
  private L: Float32Array | null = null
  private codice: string | null = null
  private zone: Zona[] = []
  private applicate = new Set<string>()
  /** ZONE E PEZZI: la zona del corpo che si sta rivedendo (null = tutto il modello), quelle confermate e quelle in più */
  private corpo: string | null = null
  /** SPEZZATO (Nico 24/12 14:47): due schermate, «Pezzi» (sagoma al centro, pezzi attorno, elenco a sinistra) e
   * «Strumenti» (tutto il resto); nei Pezzi il gruppo aperto (id) e i suoi pezzi di partenza (stanno nella sua casella) */
  private esploso: Esploso
  private elenco: ElencoPezzi
  private schermataOra: Schermata = localStorage.getItem(CHIAVE_SCHERMATA) === 'strumenti' ? 'strumenti' : 'pezzi'
  private aperto: string | null = null
  private membri = new Set<string>()
  private nascosto = false
  private inquadrato: string | null = null
  private posti: { el: HTMLElement; segno: Comment }[] = []
  /** la schermata è cambiata: a sinistra il disegno o l'elenco dei pezzi */
  suSchermata: () => void = () => {}
  private confermate = new Set<string>()
  private extra: string[] = []
  /** le zone del corpo sono cambiate (stato, scelta): il disegno di riferimento si ridisegna */
  suCorpi: () => void = () => {}
  /** tutte le zone con pezzi sono confermate (o Nico preme «🗂 Salva a livelli»): si scrive il modello a livelli */
  suDivisa: () => void = () => {}
  /** le famiglie dei pattern per punto (dal pannello dei pattern), o null */
  private fam: Uint8Array | null = null
  private scelta: Uint8Array | null = null
  private corrente: Uint8Array | null = null
  /** TAGLIO NEL SOLCO (specifica 022): il «vicino» pennellato in arancio, per punto come la scelta */
  private vicino: Uint8Array | null = null
  private seme: Lab | null = null
  private tol = 10
  private cola = false
  private salto = 25
  private passi: Passo[] = []
  private storia: Uint8Array[] = []
  /** le scelte annullate, da ripetere con Ctrl+Y / Ctrl+Maiusc+Z; una scelta nuova le svuota */
  private rifare: Uint8Array[] = []
  /** la bozza della scelta azzurra: si scrive poco dopo ogni cambiamento, solo dopo averla cercata alla riapertura */
  private bozzaPronta = false
  private timerBozza = 0
  /** ogni salvataggio dice se è riuscito (la pagina tiene fisso l'avviso finché non riesce) */
  suSalvato: (cosa: string, ok: boolean) => void = () => {}
  /** Ctrl+Z senza più passi della scelta: si annulla l'ultima modifica salvata delle zone (dallo storico) */
  suAnnullaSalvato: () => void = () => {}
  /** Ctrl+Y senza più scelte annullate in memoria: si ripete l'ultimo annulla salvato delle zone (dallo storico) */
  suRipetiSalvato: () => void = () => {}

  /** Un passo nuovo della scelta: si può annullare, e le scelte annullate prima non si ripetono più. */
  /** la cronologia della scelta azzurra (base comune): allineata a storia, voce per voce */
  readonly cron: Cronologia
  private passo (s: Uint8Array, attrezzo: string = this.strumento, nome = NOMI_SCELTA[attrezzo] ?? attrezzo) { this.storia.push(s); this.rifare = []; this.cron.nuova(attrezzo, nome) }

  /** Annulla l'ultimo passo della scelta in memoria (false = non ce ne sono). */
  private annullaScelta (): boolean {
    const s = this.storia.pop(); if (!s) return false
    if (this.scelta) this.rifare.push(this.scelta)
    this.scelta = s; this.ridisegnaScelta(); this.pannello(); this.cron.annullata(); return true
  }

  /** ↷ Ripeti: prima le scelte annullate in memoria, poi l'ultimo «Annulla» salvato. */
  ripeti () {
    const s = this.rifare.pop()
    if (!s) { this.suRipetiSalvato(); return }
    if (this.scelta) this.storia.push(this.scelta)
    this.scelta = s; this.ridisegnaScelta(); this.pannello(); this.cron.rifatta()
  }
  private strumento: Strumento = 'colore'
  private raggio = 0.015
  private daUnire: string | null = null
  /** COMPONI (Nico 21/12 19:21): i gruppi composti e, mentre si compone, i pezzi accesi */
  private insiemi: Insieme[] = []
  private accesi: Set<string> | null = null
  /** il punto cliccato e con quale strumento (per rifare la scelta gialla quando cambia il raggio) */
  private origine: { modo: Strumento; v: number } | null = null
  private ferma = true
  private mostraMargini = false
  readonly margini: MarginiPagina
  private timer = 0
  private calcolo = 0
  attivo = false
  suCatena: (c: StatoCatena[]) => void = () => {}
  /** la superficie è pronta (i pattern partono da qui) */
  suPronta: () => void = () => {}
  /** una zona è stata registrata da questi punti (i pattern li segnano come fatti) */
  suRegistrata: (punti: Uint8Array) => void = () => {}
  /** un clic sul modello che serve ad altri (gli esempi per dividere una famiglia): true = preso */
  intercetta: ((tri: number) => boolean) | null = null

  private timerSalva = 0
  private vista: Vista3d
  private strati: StratiColore
  private chiama: Chiama
  private $: (id: string) => HTMLElement
  private avvisa: (t: string, info?: boolean) => void

  constructor (vista: Vista3d, strati: StratiColore, chiama: Chiama, $: (id: string) => HTMLElement, avvisa: (t: string, info?: boolean) => void) {
    this.vista = vista; this.strati = strati; this.chiama = chiama; this.$ = $; this.avvisa = avvisa
    this.esploso = new Esploso(vista)
    this.elenco = new ElencoPezzi($)
    this.elenco.suPezzo = (id) => this.accendiPezzo(id)
    this.elenco.suGruppo = (id) => { if (this.aperto === id) this.spegniTutti(); else this.apriGruppo(id) }
    this.elenco.suSciogli = (id) => this.sciogli(id)
    this.elenco.suSopra = (u) => this.esploso.evidenzia(u)
    // gli attrezzi comuni alle due schermate si spostano dove servono (un posto solo nella pagina, un segno per tornare)
    this.posti = ['rigaScansione', 'rigaRaggio', 'sceltaColore'].map((id) => { const el = $(id), segno = document.createComment(id); el.before(segno); return { el, segno } })
    this.cron = new Cronologia($('cronologiaZone'), {
      annulla: () => this.annullaScelta(),
      ripeti: () => { if (!this.rifare.length) return false; this.ripeti(); return true },
    }, {
      chiave: 'banco.cronologia', nomeAttrezzo: (t) => $('strumentiColore').querySelector(`[data-strumento="${t}"]`)?.textContent?.trim() || NOMI_SCELTA[t] || t,
      pulsanti: { radice: () => $('strumentiColore'), attributo: 'data-strumento' },
    })
    this.margini = new MarginiPagina(chiama)
    const t = vista.tela, aClic = () => A_CLIC.includes(this.strumento)
    let giu: { x: number; y: number } | null = null, pennellando = false
    // una passata al fotogramma: il puntatore più recente, e fra l'ultimo punto e questo il pennello passa a piccoli passi
    let ultimo: [number, number, number] | null = null, inAttesa: PointerEvent | null = null
    const passata = () => {
      const e = inAttesa; inAttesa = null; if (!e) return
      const c = vista.colpo(e); this.strati.anello(c, this.raggio, this.strumento === 'gomma', this.strumento === 'vicino')
      if (!pennellando || !c) return
      const p = c.punto
      if (ultimo) {
        const d = Math.hypot(p[0] - ultimo[0], p[1] - ultimo[1], p[2] - ultimo[2]), n = Math.min(12, Math.floor(d / (this.raggio * 0.6)))
        for (let k = 1; k <= n; k++) { const f = k / (n + 1); this.pennella([ultimo[0] + (p[0] - ultimo[0]) * f, ultimo[1] + (p[1] - ultimo[1]) * f, ultimo[2] + (p[2] - ultimo[2]) * f], false) }
      }
      this.pennella(p); ultimo = p
    }
    t.addEventListener('pointerdown', (e) => {
      if (!this.attivo || e.button !== 0 || !this.sup) return
      giu = { x: e.clientX, y: e.clientY }
      if (aClic()) return
      const c = vista.colpo(e); if (!c) return
      pennellando = true; vista.orbita.enabled = false; this.passo(this.scelta!.slice()); this.pennella(c.punto); ultimo = c.punto
    })
    let sopraPronto = true
    t.addEventListener('pointermove', (e) => {
      if (this.attivo && this.strumento === 'scegli' && this.pezziAttivi && !pennellando && sopraPronto) {
        sopraPronto = false; requestAnimationFrame(() => { sopraPronto = true; this.sopraPuntatore(e) })
      }
      if (!this.attivo || aClic() || !this.sup) return
      if (!inAttesa) requestAnimationFrame(passata)
      inAttesa = e
    })
    t.addEventListener('pointerleave', () => { if (this.pezziAttivi) { this.esploso.evidenzia(null); this.elenco.evidenzia(null) } })
    addEventListener('pointerup', (e) => {
      if (pennellando) { passata(); pennellando = false; ultimo = null; vista.orbita.enabled = true; this.passi.push({ azione: this.strumento, raggio_cm: +(this.raggio * 100).toFixed(1) }); this.ridisegnaScelta(); this.pannello(); return }
      if (this.attivo && giu && this.strumento === 'scegli') {
        const clic = Math.hypot(e.clientX - giu.x, e.clientY - giu.y) <= 4; giu = null
        if (clic && this.pezziAttivi) { const u = this.esploso.sotto(vista.raggio(e)); if (u) this.accendiPezzo(u.pezzo) }
        return
      }
      // «🧩 Componi» degli Strumenti: il clic accende i pezzi (nei Pezzi si accende con 👆 Scegli: colore, riga e margini restano attrezzi)
      if (this.attivo && giu && this.accesi && !this.pezziAttivi && aClic() && Math.hypot(e.clientX - giu.x, e.clientY - giu.y) <= 4) { giu = null; const c = vista.colpo(e); if (c) this.accendi(c.tri); return }
      if (!this.attivo || !giu || !aClic() || Math.hypot(e.clientX - giu.x, e.clientY - giu.y) > 4) { giu = null; return }
      giu = null; const c = vista.colpo(e)
      // nei Pezzi gli attrezzi lavorano sul modello al centro: un clic su un pezzo staccato lo dice (prima non succedeva niente)
      if (!c && this.pezziAttivi && this.esploso.sotto(vista.raggio(e))) { this.avvisa('Gli attrezzi lavorano sul modello al centro: accendi il pezzo con 👆 Scegli, torna al suo posto e lì lo rifinisci.', true); return }
      if (!c || !this.sup || !this.L) return
      if (this.intercetta?.(c.tri)) return
      const v = this.sup.sald[c.tri * 3]; this.seme = [this.L[v * 3], this.L[v * 3 + 1], this.L[v * 3 + 2]]; this.origine = { modo: this.strumento, v }; this.ricalcola(0)
    })
    document.addEventListener('keydown', (e) => {
      if (!this.attivo || /INPUT|TEXTAREA|SELECT/.test((document.activeElement as HTMLElement)?.tagName ?? '')) return
      if (eRipeti(e)) { e.preventDefault(); this.ripeti() } else if (eAnnulla(e)) {
        e.preventDefault(); if (!this.annullaScelta()) this.suAnnullaSalvato()
      }
      if (e.key === 'Escape') this.spegniColore()
    })
    for (const b of $('vistaColore').querySelectorAll<HTMLButtonElement>('[data-vista]')) b.addEventListener('click', () => { vista.vista(b.dataset.vista as ModoVista); this.disegnaZone(); this.pannello() })
    for (const b of document.querySelectorAll<HTMLButtonElement>('#strumentiColore [data-strumento], #strumentiPezzi [data-strumento]')) b.addEventListener('click', () => { this.strumento = b.dataset.strumento as Strumento; this.strati.anello(null, 0, false); this.esploso.evidenzia(null); this.disegnaMargini(); this.pannello() })
    for (const b of $('schermate').querySelectorAll<HTMLButtonElement>('[data-schermata]')) b.addEventListener('click', () => this.cambiaSchermata(b.dataset.schermata as Schermata))
    $('bSalvaGruppo').addEventListener('click', () => { if (this.aperto) this.spegniTutti(); else this.salvaGruppo() })
    $('nomeGruppoP').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !this.aperto) this.salvaGruppo() })
    $('nomeGruppoP').addEventListener('change', () => { const g = this.insiemi.find((x) => x.id === this.aperto), t = ($('nomeGruppoP') as HTMLInputElement).value.trim(); if (g && t) { g.nome = t.slice(0, 80); this.salvaPresto(); this.pannello() } })
    $('bSpegniTutti').addEventListener('click', () => this.spegniTutti())
    $('bSciogliGruppo').addEventListener('click', () => { if (this.aperto) this.sciogli(this.aperto) })
    $('bAggiungiAccesi').addEventListener('click', () => this.aggiungiAlGruppo())
    $('bTogliAccesi').addEventListener('click', () => this.togliDalGruppo())
    $('bSvuotaP').addEventListener('click', () => $('bSvuota').click())
    $('bAnnullaP').addEventListener('click', () => { if (!this.annullaScelta()) this.suAnnullaSalvato() })
    $('bRipetiP').addEventListener('click', () => this.ripeti())
    $('bFineDivisione').addEventListener('click', () => this.confermaTutto())
    this.input('raggio', (v) => { this.raggio = v / 100 })
    this.input('confR', (v) => { strati.confronto.R = v; vista.segnaSporco() })
    this.input('lenteZoom', (v) => { strati.lente.zoom = v; vista.segnaSporco() })
    this.input('tolleranza', (v) => { this.tol = v; this.ricalcola() })
    this.input('salto', (v) => { this.salto = v; this.ricalcola() })
    $('bConfronto').addEventListener('click', () => { strati.accendiConfronto(!strati.confronto.acceso); this.pannello() })
    $('bLente').addEventListener('click', () => { strati.accendiLente(!strati.lente.accesa); this.pannello() })
    $('bCola').addEventListener('click', () => { this.cola = !this.cola; this.ricalcola(0) })
    $('bFerma').addEventListener('click', () => { this.ferma = !this.ferma; this.ricalcola(0) })
    $('bMargini').addEventListener('click', () => { this.mostraMargini = !this.mostraMargini; this.disegnaMargini(); this.pannello(false) })
    this.input('sogliaPiega', (v) => { this.margini.soglia(v, this.sup, this.L); this.disegnaMargini(); if (this.origine && this.origine.modo !== 'colore') this.ricalcola() })
    $('bStringi').addEventListener('click', () => { this.tol = Math.max(0.5, this.tol / 1.15); this.ricalcola(0) })
    $('bAllarga').addEventListener('click', () => { this.tol = Math.min(40, this.tol * 1.15); this.ricalcola(0) })
    $('bAggiungi').addEventListener('click', () => this.metti(1))
    $('bTogli').addEventListener('click', () => this.metti(0))
    $('bSvuota').addEventListener('click', () => { if (!this.scelta) return; this.passo(this.scelta.slice(), 'svuota', 'Scelta svuotata'); this.scelta.fill(0); this.vicino = null; this.passi = []; this.ridisegnaScelta(); this.pannello() })
    $('bSolco').addEventListener('click', () => this.nelSolco())
    $('bComponi').addEventListener('click', () => { this.accesi = this.accesi ? null : new Set(); if (this.accesi && !A_CLIC.includes(this.strumento)) this.strumento = 'colore'; this.cambiaZone(); if (this.accesi) this.avvisa('Clic sui pezzi del modello: si accendono (un altro clic li spegne). Per i ritocchi di fino 🖌 Pennello e ⤵ nel pezzo; poi dai un nome e «Fai gruppo».', true) })
    $('bFaiGruppo').addEventListener('click', () => this.faiGruppo())
    $('bSpegni').addEventListener('click', () => this.spegniColore())
    $('bRegistra').addEventListener('click', () => this.registra())
    $('bConferma').addEventListener('click', () => this.conferma())
    $('bLivelli').addEventListener('click', () => this.suDivisa())
    $('bTuttoModello').addEventListener('click', () => this.scegliCorpo(null))
    $('zoneTexture').addEventListener('change', () => this.disegnaZone())
    const sel = $('materialeNuovo') as HTMLSelectElement
    sel.replaceChildren(...MATERIALI.map((m) => new Option(m, m)))
    const pal = $('palette') as HTMLCanvasElement, lb = $('luminosita') as HTMLCanvasElement
    pal.addEventListener('click', (e) => { if (!this.seme) return; const r = pal.getBoundingClientRect(), H = this.scala(); this.seme = [this.seme[0], this.seme[1] + (((e.clientX - r.left) / r.width) * 2 - 1) * H, this.seme[2] - (((e.clientY - r.top) / r.height) * 2 - 1) * H]; this.ricalcola(0) })
    pal.addEventListener('wheel', (e) => { e.preventDefault(); this.tol = Math.max(0.5, Math.min(40, this.tol * (e.deltaY < 0 ? 1.1 : 1 / 1.1))); this.ricalcola() }, { passive: false })
    lb.addEventListener('click', (e) => { if (!this.seme) return; const r = lb.getBoundingClientRect(); this.seme = [100 - ((e.clientY - r.top) / r.height) * 100, this.seme[1], this.seme[2]]; this.ricalcola(0) })
    if (this.schermataOra === 'pezzi') this.strumento = 'scegli'
  }

  private input (id: string, f: (v: number) => void) { const r = this.$(id) as HTMLInputElement; r.addEventListener('input', () => { f(Number(r.value)); this.pannello(false) }) }

  /** Il modello aperto, le sue zone e le pieghe salvate (o null): la superficie si prepara entrando nella fase. */
  carica (codice: string | null, zone: ZoneColore | null, pieghe: PiegheSalvate | null = null) {
    const stesso = codice === this.codice && this.sup?.nt === this.vista.triangoli.length / 9
    if (codice !== this.codice) this.daSalvare = false
    this.codice = codice; if (!stesso) { this.sup = null; this.L = null; this.svelto = null; this.margini.carica(pieghe) }
    this.svelto?.facce.fill(0)
    this.scelta = this.sup ? new Uint8Array(this.sup.nv) : null; this.vicino = null; this.corrente = null; this.seme = null; this.origine = null; this.passi = []; this.storia = []; this.rifare = []; this.cron.svuota(); this.daUnire = null
    clearTimeout(this.timerBozza); this.bozzaPronta = false
    if (this.sup) void this.ritrovaBozza()
    const n = this.vista.triangoli.length / 9
    this.zone = zone && zone.triangoli === n ? zone.zone.map((z) => ({ ...z, f: spacchetta(z.facce, n) })) : []
    this.applicate = new Set(zone && zone.triangoli === n ? zone.applicate ?? [] : [])
    this.confermate = new Set(zone && zone.triangoli === n ? zone.confermate ?? [] : []); this.insiemi = zone && zone.triangoli === n ? zone.insiemi ?? [] : []; this.accesi = null; this.seguiProposte(); this.extra = zone && zone.triangoli === n ? zone.corpi_extra ?? [] : []; this.corpo = null
    if (zone && zone.triangoli !== n) this.avvisa(`Le zone salvate erano per un modello di ${zone.triangoli} triangoli: questo ne ha ${n}. Non le carico.`)
    this.esploso.svuota(); this.aperto = null; this.membri.clear(); if (this.schermataOra === 'pezzi') this.accesi = new Set()
    this.strati.nuovoModello(); this.strati.scelta(null, null); this.disegnaZone(); this.nascondi(); this.pannello(); this.suCorpi()
  }

  /** Le zone del corpo da rivedere (le sette più quelle in più), col loro stato per il disegno. */
  corpi (): { nome: string; stato: 'vuota' | 'rivedere' | 'confermata'; pezzi: number; scelta: boolean }[] {
    const tutti = [...CORPI, ...this.extra, ...this.zone.map((z) => z.corpo).filter((c): c is string => !!c && !(CORPI as readonly string[]).includes(c) && !this.extra.includes(c))]
    return [...new Set(tutti)].map((nome) => { const pezzi = this.zone.filter((z) => z.corpo === nome).length
      return { nome, pezzi, scelta: nome === this.corpo, stato: this.confermate.has(nome) ? 'confermata' : pezzi ? 'rivedere' : 'vuota' } })
  }

  /** Si rivede una zona del corpo (o tutto il modello): solo i suoi pezzi si vedono e si elencano. */
  scegliCorpo (c: string | null) { this.corpo = c; this.disegnaZone(); this.pannello(); this.suCorpi() }

  /** Una zona del corpo in più (mantello, arma…): si sceglie subito. */
  aggiungiCorpo (nome: string) {
    const c = nome.trim().toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '').slice(0, 40)
    if (!/^[a-z]/.test(c)) { this.avvisa('Il nome della zona deve cominciare con una lettera.'); return }
    if (![...CORPI, ...this.extra].includes(c)) this.extra.push(c)
    this.scegliCorpo(c); this.salvaPresto()
  }

  /** I triangoli dei pezzi di una zona del corpo (per inquadrarla), o null se non ha pezzi. */
  facceCorpo (c: string): Uint8Array | null {
    const zz = this.zone.filter((z) => z.corpo === c); if (!zz.length) return null
    const f = new Uint8Array(this.vista.triangoli.length / 9); for (const z of zz) for (let t = 0; t < f.length; t++) if (z.f[t]) f[t] = 1
    return f
  }

  /** Si conferma (o si riapre) la divisione di tutto il modello, cioè di ogni zona del corpo che ha pezzi. */
  private confermaTutto () {
    const tutte = this.corpi().filter((x) => x.pezzi).map((x) => x.nome); if (!tutte.length) return
    const giaTutte = tutte.every((x) => this.confermate.has(x))
    for (const x of tutte) { if (giaTutte) this.confermate.delete(x); else this.confermate.add(x) }
    this.salvaPresto(); this.pannello(); this.suCorpi()
    if (!giaTutte) { this.avvisa('Divisione di tutto il modello confermata: scrivo il modello a livelli.', true); this.suDivisa() }
  }

  private conferma () {
    const c = this.corpo
    if (!c) { this.confermaTutto(); return }
    if (this.confermate.has(c)) this.confermate.delete(c); else this.confermate.add(c)
    this.salvaPresto(); this.pannello(); this.suCorpi()
    if (this.confermate.has(c)) this.avvisa(`Divisione di «${nomeCorpo(c)}» confermata.`, true)
    if (this.confermate.has(c) && this.divisioneFinita()) this.suDivisa()
  }

  /** Ogni zona che ha pezzi è confermata. */
  divisioneFinita (): boolean { const z = this.corpi().filter((x) => x.pezzi); return z.length > 0 && z.every((x) => this.confermate.has(x.nome)) }

  /** I pezzi per il modello a livelli: nome, triangoli, gruppo, zona, materiale e tag. */
  pezziPerLivelli (): PezzoLivelli[] {
    const di = new Map(this.insiemiVivi().flatMap((g) => g.pezzi.map((p) => [p, g.nome] as const)))
    return this.zone.filter((z) => z.n > 0).map((z) => ({ nome: z.nome, f: z.f, materiale: z.materiale, ...(z.gruppo ? { gruppo: z.gruppo } : {}), ...(z.corpo ? { corpo: z.corpo } : {}), ...(z.tag ? { tag: z.tag } : {}), ...(di.has(z.id) ? { insieme: di.get(z.id) } : {}) }))
  }

  /** ⤵ La scelta azzurra va in questo pezzo e lascia gli altri pezzi (un triangolo sta in un pezzo solo). */
  private mettiInPezzo (z: Zona) {
    const s = this.sup; if (!s || !this.scelta) return
    const f = facceDa(s, this.scelta), n = conta(f)
    if (!n) { this.avvisa('Prima prendi i triangoli: pennello, colore o fino ai margini.'); return }
    for (const a of this.zone) if (a !== z && a.corpo) { let tolti = 0; for (let t = 0; t < f.length; t++) if (f[t] && a.f[t]) { a.f[t] = 0; tolti++ } if (tolti) { a.n = conta(a.f); a.facce = impacchetta(a.f); a.passi = a.passi.concat([{ azione: 'tolti', verso: z.nome, triangoli: tolti }]) } }
    for (let t = 0; t < f.length; t++) if (f[t]) z.f[t] = 1
    z.n = conta(z.f); z.facce = impacchetta(z.f); z.passi = z.passi.concat([{ azione: 'messi', triangoli: n }, ...this.passi])
    this.zone = this.zone.filter((a) => a.n > 0)
    this.storia = []; this.rifare = []; this.scelta.fill(0); this.vicino = null; this.corrente = null; this.passi = []
    if (z.corpo && this.confermate.delete(z.corpo)) this.suCorpi()
    this.ridisegnaScelta(); this.cambiaZone(); this.avvisa(`${n.toLocaleString('it')} triangoli in «${z.nome}».`, true)
  }

  /** Entrando nella fase: la superficie (punti saldati) e i colori della texture, una volta per modello. */
  entra () {
    this.attivo = true; this.strati.acceso = true
    if (this.vista.modoVista === 'argilla') this.vista.vista('texture')
    this.prepara()
    this.pulisciMicropezzi()
    this.portaAttrezzi()
    this.disegnaZone(); this.disegnaMargini(); this.pannello()
    this.inquadraPezzi()
  }

  /** La superficie, i colori, le famiglie e i margini del modello, se non ci sono ancora (anche da fuori: ✂ dalla fetta). */
  prepara () {
    if (!this.sup && this.codice && this.vista.triangoli.length) {
      const t0 = performance.now(), s = salda(this.vista.triangoli), t1 = performance.now()
      this.L = labPerPunto(s, coloriAngoli(this.vista.maglie, s.sald.length)); this.sup = s; this.scelta = new Uint8Array(s.nv)
      console.info(`Colore: ${s.nt} triangoli, ${s.nv} punti saldati in ${Math.round(t1 - t0)} ms, colori in ${Math.round(performance.now() - t1)} ms`)
      this.suPronta()
      this.margini.prepara(s, this.L, this.codice)
      void this.ritrovaBozza()
    }
    return this.sup
  }

  /** Triangoli presi da fuori (✂ dalla fetta) aggiunti alla scelta azzurra, col loro passo. */
  aggiungiAScelta (facce: Uint8Array, passo: Passo) {
    if (!this.sup || !this.scelta) return
    this.passo(this.scelta.slice(), 'fetta', '✂ dalla fetta'); const p = puntiDa(this.sup, facce)
    for (let v = 0; v < p.length; v++) if (p[v]) this.scelta[v] = 1
    this.passi.push(passo); this.ridisegnaScelta(); this.pannello()
  }

  esci () { this.attivo = false; this.esploso.evidenzia(null); this.esploso.spegni(); this.strati.acceso = false; this.strati.anello(null, 0, false); this.vista.vista('argilla') }

  /** I conti per il pennello svelto (una volta per modello): punti in cubetti, triangoli di ogni punto, scelta per triangolo. */
  private svelto: { ind: IndiceSpaziale; tdp: { inizio: Uint32Array; tri: Uint32Array }; facce: Uint8Array } | null = null

  /**
   * Una pennellata: solo i punti vicini, e della scelta azzurra si aggiornano solo i triangoli dei punti cambiati
   * (Nico 24/12: «è lento quando uso il tool»: prima ogni passata guardava tutto il modello e ridisegnava tutta la scelta).
   * Giallo e arancio, che cambiano di rado, si ridisegnano da capo al fotogramma solo se la passata li ha toccati.
   */
  private pennella (p: [number, number, number], disegna = true) {
    const s = this.sup!, sel = this.scelta!
    if (!this.svelto || this.svelto.facce.length !== s.nt) this.svelto = { ind: indiceSpaziale(s), tdp: triangoliDiPunto(s), facce: facceDa(s, sel) }
    const { ind, tdp, facce } = this.svelto, cambiati: number[] = []
    let altri = 0
    if (this.strumento === 'vicino') {
      if (!this.vicino || this.vicino.length !== s.nv) this.vicino = new Uint8Array(s.nv)
      altri += pennellaVeloce(s, ind, this.vicino, p, this.raggio, 1); pennellaVeloce(s, ind, sel, p, this.raggio, 0, cambiati)
    } else {
      const val = this.strumento === 'pennello' ? 1 : 0
      pennellaVeloce(s, ind, sel, p, this.raggio, val, cambiati)
      if (!val && this.corrente) altri += pennellaVeloce(s, ind, this.corrente, p, this.raggio, 0)
      if (this.vicino) altri += pennellaVeloce(s, ind, this.vicino, p, this.raggio, 0)
    }
    for (const v of cambiati) for (let x = tdp.inizio[v]; x < tdp.inizio[v + 1]; x++) {
      const t = tdp.tri[x], on = sel[s.sald[t * 3]] + sel[s.sald[t * 3 + 1]] + sel[s.sald[t * 3 + 2]] >= 2 ? 1 : 0
      if (facce[t] !== on) { facce[t] = on; this.strati.cambiaScelta(t, !!on) }
    }
    if (altri) { this.sveltoSporco = true }
    if (!disegna) return
    cancelAnimationFrame(this.calcolo)
    this.calcolo = requestAnimationFrame(() => { if (this.sveltoSporco) { this.sveltoSporco = false; this.ridisegnaScelta() } else this.strati.fineCambi() })
  }
  private sveltoSporco = false

  /**
   * ✂ Nel solco (specifica 022): la scelta azzurra è «questo è il pezzo», il vicino arancio «questo è il vicino»; il
   * taglio minimo fra i due, nella scatola che li contiene allargata, prende il pezzo fino al solco e diventa la scelta.
   */
  private nelSolco () {
    const s = this.sup; if (!s || !this.scelta) return
    // semi = i triangoli che toccano un punto pennellato (su un modello a triangoli grandi il pennello ne copre pochi interi)
    const tocca = (p: Uint8Array | null) => { const f = new Uint8Array(s.nt); if (p) for (let t = 0; t < s.nt; t++) f[t] = p[s.sald[t * 3]] | p[s.sald[t * 3 + 1]] | p[s.sald[t * 3 + 2]]; return f }
    const dentro = tocca(this.scelta), fuori = tocca(this.vicino)
    for (let t = 0; t < s.nt; t++) if (dentro[t] && fuori[t]) dentro[t] = 0
    if (!conta(dentro) || !conta(fuori)) { this.avvisa('Per tagliare nel solco: 🖌 pennella un po\' del pezzo (azzurro) e ✂ un po\' del vicino (arancio), poi «✂ Nel solco».'); return }
    const t0 = performance.now(), x = tagliaInScatola(s, dentro, fuori)
    if (!x) { this.avvisa('Il taglio nel solco non è riuscito: prova a pennellare un po\' di più del pezzo e del vicino.'); return }
    this.passo(this.scelta.slice(), 'nelSolco', '✂ Nel solco')
    this.scelta = puntiDa(s, x.facce); this.vicino = null; this.corrente = null
    this.passi.push({ azione: 'taglio_solco', solco: x.solco ? x.solco[1] : null, da_guardare: x.daGuardare, triangoli: x.n })
    this.ridisegnaScelta(); this.pannello()
    const ms = Math.round(performance.now() - t0)
    this.avvisa(!x.latiBordo ? `Il pezzo era già staccato dal vicino: preso tutto (${x.n.toLocaleString('it')} triangoli). Poi «⤵» nel pezzo giusto.` : x.daGuardare ? `Tagliato (${x.n.toLocaleString('it')} triangoli, ${ms} ms), ma il bordo non sta in un solco netto: controlla e ritocca col pennello.` : `Tagliato nel solco: ${x.n.toLocaleString('it')} triangoli in azzurro (${ms} ms). Ritocca se serve, poi «⤵» nel pezzo giusto.`, true)
  }

  private ricalcola (ms = 60) {
    clearTimeout(this.timer)
    this.timer = window.setTimeout(() => {
      const s = this.sup, L = this.L, M = this.margini.M, o = this.origine; if (!s || !L || !this.seme) return
      const t0 = performance.now()
      if (o?.modo === 'margini' && M) this.corrente = finoAiMargini(s, M, L, o.v, this.tol)
      else if (o?.modo === 'linea' && M) { this.corrente = linea(s, M, o.v); if (!this.corrente) this.avvisa('Nessuna linea di margine qui vicino.') }
      else this.corrente = perColore(s, L, { seme: this.seme, tol: this.tol, cola: this.cola, salto: this.salto, ferma: this.cola && this.ferma ? M : null })
      this.ridisegnaScelta(); this.pannello()
      console.info(`${o?.modo ?? 'colore'}: ${Math.round(performance.now() - t0)} ms`)
    }, ms)
    this.pannello(false)
  }

  /** Le famiglie dei pattern sono cambiate: i margini si rifanno (e si ridisegnano se accesi). */
  famiglie (fam: Uint8Array | null) { this.fam = fam; this.margini.famiglie(fam, this.sup, this.L); this.disegnaMargini() }

  /** Per 🧠 Completa: la superficie, le famiglie dei pattern (per punto) e i triangoli della scelta azzurra. */
  perCompleta () {
    if (!this.sup || !this.scelta) return null
    return { s: this.sup, fam: this.fam, scelta: facceDa(this.sup, this.scelta) }
  }

  private disegnaMargini () {
    const s = this.sup, M = this.margini.M
    // nei Pezzi la riga e «fino ai margini» li mostrano da soli: servono per vedere dove cliccare
    const vedi = this.mostraMargini || (this.pezziAttivi && (this.strumento === 'linea' || this.strumento === 'margini'))
    if (!vedi || !s || !M) { this.strati.margini(null); return }
    // per vederli: ogni triangolo che tocca un margine (la linea è larga un punto)
    const f = new Uint8Array(s.nt); for (let t = 0; t < s.nt; t++) if (M[s.sald[t * 3]] || M[s.sald[t * 3 + 1]] || M[s.sald[t * 3 + 2]]) f[t] = 1
    this.strati.margini(f)
  }

  private metti (val: 0 | 1) {
    if (!this.corrente || !this.scelta || !this.seme) return
    this.passo(this.scelta.slice(), this.origine?.modo ?? 'colore', val ? 'Aggiunto alla scelta' : 'Tolto dalla scelta')
    for (let v = 0; v < this.corrente.length; v++) if (this.corrente[v]) this.scelta[v] = val
    const modo = this.origine?.modo ?? 'colore'
    this.passi.push({ azione: val ? 'aggiungi' : 'togli', strumento: modo, colore_lab: this.seme.map((x) => +x.toFixed(1)), tolleranza: +this.tol.toFixed(2), cola: modo === 'colore' && this.cola ? this.salto : null, ferma_ai_margini: modo === 'colore' && this.cola && this.ferma })
    this.corrente = null; this.ridisegnaScelta(); this.pannello()
  }

  private spegniColore () { this.seme = null; this.origine = null; this.corrente = null; this.ridisegnaScelta(); this.pannello() }

  private ridisegnaScelta () {
    const s = this.sup; if (!s) { this.strati.scelta(null, null); return }
    const f = this.scelta && facceDa(s, this.scelta)
    if (this.svelto && f) this.svelto.facce = f.slice()
    this.strati.scelta(f, this.corrente && facceDa(s, this.corrente), this.vicino && facceDa(s, this.vicino))
    this.bozzaPresto()
  }

  /** La scelta azzurra non registrata va nella bozza del fascicolo 1,5 s dopo l'ultimo cambiamento (vuota = niente bozza). */
  private bozzaPresto () {
    if (!this.bozzaPronta || !this.codice) return
    clearTimeout(this.timerBozza)
    const codice = this.codice
    this.timerBozza = window.setTimeout(() => {
      if (codice !== this.codice || !this.sup || !this.scelta) return
      const n = conta(this.scelta), dati = n ? { punti: this.sup.nv, scelta: impacchetta(this.scelta), passi: this.passi } : null
      void this.chiama(() => window.banco.azione('banco.bozza', { codice, nome: 'scelta_colore', dati }))
    }, 1500)
  }

  /** Alla riapertura: la scelta azzurra rimasta a metà (es. dopo una chiusura improvvisa) torna, se è di questo modello. */
  private async ritrovaBozza () {
    const codice = this.codice, s = this.sup; if (!codice || !s) return
    const b = await this.chiama(() => window.banco.azione<{ punti?: number; scelta?: string; passi?: Passo[] } | null>('banco.bozza-leggi', { codice, nome: 'scelta_colore' }))
    if (codice !== this.codice || s !== this.sup) return
    if (b && b.punti === s.nv && typeof b.scelta === 'string') {
      try {
        const sc = spacchetta(b.scelta, s.nv), n = conta(sc)
        if (n && this.scelta && !conta(this.scelta)) { this.scelta = sc; this.passi = Array.isArray(b.passi) ? b.passi : []; this.ridisegnaScelta(); this.pannello(); this.avvisa(`Ho ritrovato la scelta azzurra che non avevi registrato (${n.toLocaleString('it')} punti): continua, «✓ Registra» o «Svuota».`, true) }
      } catch { /* bozza di un'altra forma: si lascia perdere */ }
    }
    this.bozzaPronta = true
  }

  private registra () {
    const s = this.sup; if (!s || !this.scelta) return
    const f = facceDa(s, this.scelta), n = conta(f)
    if (!n) { this.avvisa('La scelta azzurra è vuota: «+ Aggiungi» o il pennello prima.'); return }
    const mat = (this.$('materialeNuovo') as HTMLSelectElement).value as Materiale, nomeEl = this.$('nomeNuovo') as HTMLInputElement
    const nome = nomeEl.value.trim() || `${mat} ${this.zone.filter((z) => z.materiale === mat).length + 1}`
    // nella revisione di una zona del corpo il pezzo nuovo è di quella zona e prende i suoi triangoli agli altri pezzi
    if (this.corpo) for (const a of this.zone) if (a.corpo) { let tolti = 0; for (let t = 0; t < f.length; t++) if (f[t] && a.f[t]) { a.f[t] = 0; tolti++ } if (tolti) { a.n = conta(a.f); a.facce = impacchetta(a.f) } }
    this.zone = this.zone.filter((a) => a.n > 0)
    this.zone.push({ id: `z-${Date.now().toString(36)}`, nome, materiale: mat, ...(this.seme ? { colore_lab: this.seme.map((x) => +x.toFixed(1)) as Lab } : {}), nascosta: false, spenta: false, passi: this.passi, n, facce: impacchetta(f), f, ...(this.corpo ? { corpo: this.corpo } : {}) })
    this.suRegistrata(this.scelta.slice())
    this.scelta.fill(0); this.vicino = null; this.corrente = null; this.passi = []; this.storia = []; this.rifare = []; nomeEl.value = ''
    this.ridisegnaScelta(); this.disegnaZone(); this.salvaPresto(); this.pannello()
    this.avvisa(`Zona «${nome}» (${mat}): ${n.toLocaleString('it')} triangoli. I passi sono registrati.`, true)
  }

  get superficie () { return this.sup }
  get modello () { return this.codice }

  /** Una scelta pronta da fuori (una famiglia di pattern) con nome, materiale e passi proposti. */
  mettiInScelta (punti: Uint8Array, p: { nome: string; materiale: Materiale; passi: Passo[]; seme: Lab }) {
    if (!this.scelta) return
    this.passo(this.scelta.slice(), 'proposta', `Proposta «${p.nome}»`); this.scelta.set(punti); this.corrente = null; this.seme = p.seme; this.passi = p.passi
    ;(this.$('nomeNuovo') as HTMLInputElement).value = p.nome; (this.$('materialeNuovo') as HTMLSelectElement).value = p.materiale
    this.ridisegnaScelta(); this.pannello()
  }

  /** Un automatismo (riconoscitore, pezzi) è già stato messo in zone? Si ricorda nel fascicolo, con le zone. */
  applicata (chiave: string) { return this.applicate.has(chiave) }

  /** Le zone di un automatismo, tutte insieme, e il segno che non va rimesso (un solo salvataggio). */
  applica (chiave: string, zone: { nome: string; materiale: Materiale; facce: Uint8Array; passi: Passo[]; colore_lab?: Lab; corpo?: string }[]) {
    this.applicate.add(chiave)
    for (const z of zone) this.nuovaZona(z)
    this.cambiaZone()
  }

  /** Una zona già fatta (le famiglie che diventano zone tutte insieme). */
  aggiungiZona (z: { nome: string; materiale: Materiale; facce: Uint8Array; passi: Passo[]; colore_lab?: Lab }) {
    if (this.nuovaZona(z)) this.cambiaZone()
  }

  private nuovaZona (z: { nome: string; materiale: Materiale; facce: Uint8Array; passi: Passo[]; colore_lab?: Lab; corpo?: string }) {
    const n = conta(z.facce); if (!n) return false
    this.zone.push({ id: `z-${Date.now().toString(36)}-${this.zone.length}`, nome: z.nome, materiale: z.materiale, ...(z.colore_lab ? { colore_lab: z.colore_lab.map((x) => +x.toFixed(1)) as Lab } : {}), nascosta: false, spenta: false, passi: z.passi, n, facce: impacchetta(z.facce), f: z.facce, ...(z.corpo ? { corpo: z.corpo } : {}) })
    return true
  }

  private disegnaZone () {
    const pezzi = this.pezziVeri()
    if (this.pezziAttivi && pezzi.length) {
      if (!this.accesi) this.accesi = new Set()
      // le maglie dello spezzato copiano l'indice del modello: prima si rimettono i triangoli nascosti negli Strumenti
      if (this.nascosto) { this.strati.nascondi(null); this.nascosto = false }
      this.esploso.mostra(pezzi.map((z) => ({ id: z.id, f: z.f, n: z.n })), this.unitaDi(), this.accesi)
      // sopra lo spezzato niente colori delle zone: ogni pezzo si vede con la sua texture, la sagoma è grigia
      this.strati.zone([], true); this.strati.conEsploso = true; this.inquadraPezzi(); return
    }
    this.esploso.spegni(); this.strati.conEsploso = false
    if (this.accesi) {
      // COMPONI: i pezzi accesi coi loro colori, gli altri grigi; quelli già in un gruppo spariscono (nascondi)
      const inGruppo = this.inGruppo(), qui = this.zone.filter((z) => !inGruppo.has(z.id) && (!this.corpo || z.corpo === this.corpo))
      this.strati.zone(qui.map((z, i) => ({ facce: z.f, colore: this.accesi!.has(z.id) ? COLORI_PEZZI[i % COLORI_PEZZI.length] : (i % 2 ? 0x5a5f66 : 0x7a8089) })), false)
      return
    }
    // nella revisione di una zona del corpo si vedono solo i suoi pezzi, ognuno col suo colore (pezzi vicini diversi)
    const qui = this.zone.filter((z) => !z.spenta && !z.nascosta && (!this.corpo || z.corpo === this.corpo))
    this.strati.zone(qui.map((z, i) => ({ facce: z.f, colore: this.corpo ? COLORI_PEZZI[i % COLORI_PEZZI.length] : COLORE_MATERIALE[z.materiale] })), this.vista.modoVista === 'texture')
    // sulla texture le zone si vedono solo a richiesta; i pezzi della zona che si rivede si vedono sempre
    if (this.vista.modoVista === 'texture' && !this.corpo && !(this.$('zoneTexture') as HTMLInputElement).checked) this.strati.zone([], true)
  }

  private nascondi () {
    if (this.pezziAttivi) return   // nello spezzato non si nasconde niente: la sagoma è il modello intero
    const inGruppo = this.accesi ? this.inGruppo() : new Set<string>()
    const via = this.zone.filter((z) => z.nascosta || inGruppo.has(z.id))
    if (!via.length) { if (this.nascosto) this.strati.nascondi(null); this.nascosto = false; return }
    const f = new Uint8Array(this.vista.triangoli.length / 9); for (const z of via) for (let t = 0; t < f.length; t++) if (z.f[t]) f[t] = 1
    this.strati.nascondi(f); this.nascosto = true
  }

  private cambiaZone () { this.disegnaZone(); this.nascondi(); this.salvaPresto(); this.pannello(); this.suCorpi() }

  /** c'è una modifica non ancora sul disco (in attesa del salvataggio o salvataggio fallito) */
  daSalvare = false
  private salvaPresto () { clearTimeout(this.timerSalva); this.daSalvare = true; this.timerSalva = window.setTimeout(() => void this.salva(), 800) }

  async salva () {
    clearTimeout(this.timerSalva)
    if (!this.codice) return
    const codice = this.codice, zone: ZoneColore = { formato: 'zone-colore/1', triangoli: this.vista.triangoli.length / 9, zone: this.zone.map(({ f: _f, ...z }) => z), ...(this.applicate.size ? { applicate: [...this.applicate] } : {}),
      ...(this.confermate.size ? { confermate: [...this.confermate] } : {}), ...(this.extra.length ? { corpi_extra: this.extra } : {}),
      ...(this.insiemiVivi().length ? { insiemi: this.insiemiVivi() } : {}) }
    const ok = !!(await this.chiama(() => window.banco.azione('banco.colore', { codice, zone })))
    this.suSalvato('zone e pezzi', ok)
    if (!ok) return
    if (codice === this.codice) this.daSalvare = false
    const c = await this.chiama(() => window.banco.azione<StatoCatena[]>('banco.catena', { codice }))
    if (c && codice === this.codice) this.suCatena(c)
  }

  private scala () { return Math.max(6, this.tol * 3) }

  /** Il pannello rispecchia lo stato; «tutto» = anche l'elenco delle zone. */
  private pannello (tutto = true) {
    const $ = this.$, v = this.vista.modoVista, nS = this.scelta ? conta(this.scelta) : 0
    for (const b of $('vistaColore').querySelectorAll<HTMLButtonElement>('[data-vista]')) b.classList.toggle('forte', b.dataset.vista === v)
    for (const b of document.querySelectorAll<HTMLButtonElement>('#strumentiColore [data-strumento], #strumentiPezzi [data-strumento]')) b.classList.toggle('forte', b.dataset.strumento === this.strumento)
    $('rigaRaggio').hidden = A_CLIC.includes(this.strumento); ($('raggio') as HTMLInputElement).value = String(this.raggio * 100); $('raggio').nextElementSibling!.textContent = `${(this.raggio * 100).toLocaleString('it', { maximumFractionDigits: 1 })} cm`
    $('bConfronto').classList.toggle('forte', this.strati.confronto.acceso); $('rigaConfR').hidden = !this.strati.confronto.acceso
    $('bLente').classList.toggle('forte', this.strati.lente.accesa); $('rigaZoom').hidden = !this.strati.lente.accesa
    $('lenteZoom').nextElementSibling!.textContent = `×${this.strati.lente.zoom}`
    $('sceltaColore').hidden = !this.seme
    $('infoColore').textContent = !this.codice ? 'Apri un modello.' : !this.sup ? 'Preparo i colori del modello…' : this.seme ? '' : INFO[this.strumento]
    $('bMargini').classList.toggle('forte', this.mostraMargini)
    $('rigaPiega').hidden = !this.mostraMargini; ($('sogliaPiega') as HTMLInputElement).value = String(this.margini.gradi); $('sogliaPiega').nextElementSibling!.textContent = `${this.margini.gradi}°`
    if (this.seme) {
      $('campione').style.background = cssLab(this.seme); ($('tolleranza') as HTMLInputElement).value = String(this.tol)
      $('tolleranza').nextElementSibling!.textContent = `ΔE ${this.tol.toLocaleString('it', { maximumFractionDigits: 1 })}`
      const diColore = (this.origine?.modo ?? 'colore') === 'colore'
      $('rigaCola').hidden = !diColore; $('bFerma').hidden = !this.cola; $('bFerma').classList.toggle('forte', this.ferma)
      $('bCola').classList.toggle('forte', this.cola); $('rigaSalto').hidden = !this.cola; ($('salto') as HTMLInputElement).value = String(this.salto); $('salto').nextElementSibling!.textContent = `ΔE ${this.salto}`
      $('contaColore').textContent = `${(this.corrente ? conta(this.corrente) : 0).toLocaleString('it')} punti in giallo${diColore ? ' (simili)' : this.origine?.modo === 'linea' ? ' (la linea)' : ' (fino ai margini)'}`
      this.palette()
    }
    $('contaScelta').textContent = `scelta: ${nS.toLocaleString('it')} punti`
    ;($('bSolco') as HTMLButtonElement).disabled = !nS || !this.vicino || !conta(this.vicino)
    ;($('bRegistra') as HTMLButtonElement).disabled = !nS
    const c = this.corpo, qui = c ? this.zone.filter((z) => z.corpo === c) : this.zone.filter((z) => z.corpo)
    $('nomeCorpo').textContent = c ? `Zona: ${nomeCorpo(c)}` : 'Tutto il modello'
    $('contoCorpo').textContent = c ? `${qui.length} pezzi${this.confermate.has(c) ? ' · confermata' : ''}` : `${this.confermate.size} zone confermate su ${this.corpi().filter((x) => x.pezzi).length}`
    $('infoRevisione').textContent = !this.zone.some((z) => z.corpo) ? 'La scansione a pezzi di questo modello non c\'è ancora: puoi dividere a mano, zona per zona, scegliendola sul disegno.'
      : c ? 'Guarda i pezzi sul modello. Dove sono sbagliati prendi i triangoli e premi ⤵ sul pezzo giusto. Poi conferma.' : 'Scegli una zona sul disegno a sinistra: il modello mostra solo i suoi pezzi.'
    const conPezzi = this.corpi().filter((x) => x.pezzi), tutteOk = conPezzi.length > 0 && conPezzi.every((x) => this.confermate.has(x.nome))
    const bc = $('bConferma') as HTMLButtonElement; bc.disabled = c ? false : !conPezzi.length
    bc.textContent = (c ? this.confermate.has(c) : tutteOk) ? '↺ Riapri la divisione' : c ? '✓ Conferma la divisione' : '✓ Conferma tutta la divisione'
    $('bTuttoModello').hidden = !c
    $('bLivelli').hidden = !!c || !this.confermate.size
    $('bComponi').classList.toggle('forte', !!this.accesi); $('rigaGruppo').hidden = !this.accesi
    $('contaAccesi').textContent = this.accesi ? `${this.accesi.size} pezzi accesi` : ''
    this.pannelloPezzi(nS, tutteOk)
    if (tutto) { this.elencoZone(); this.elencoInsiemi(); if (this.schermataOra === 'pezzi') this.elencoPezzi() }
  }

  // ——— LA SCHERMATA DEI PEZZI (Nico 24/12 14:47) ———

  get schermata (): Schermata { return this.schermataOra }
  /** lo spezzato è a schermo: fase aperta e schermata dei pezzi */
  private get pezziAttivi () { return this.attivo && this.schermataOra === 'pezzi' }
  /** i pezzi della divisione (quelli con una zona del corpo: scansione o rifinitura), dall'alto in basso */
  private pezziVeri (): Zona[] { return this.zone.filter((z) => z.corpo) }

  /** le regole dei micropezzi: il file regole/micropezzi.json, ritoccabile per questo PC (localStorage banco.micropezzi) */
  private regoleMicro: RegoleMicropezzi = REGOLE_MICROPEZZI
  private regoleLette = (async () => {
    try { const r = await (await fetch('regole/micropezzi.json')).json() as Partial<RegoleMicropezzi>; if (typeof r.lato === 'number') this.regoleMicro = { lato: r.lato } } catch { /* valgono quelle di base */ }
    try { const r = JSON.parse(localStorage.getItem('banco.micropezzi') ?? 'null') as Partial<RegoleMicropezzi> | null; if (r && typeof r.lato === 'number') this.regoleMicro = { lato: r.lato } } catch { /* idem */ }
  })()

  /**
   * MICROPEZZI (Nico 24/12): le schegge dei pezzi della scansione più piccole della soglia passano al pezzo vicino con
   * cui condividono più lato. Una volta per modello e per soglia (segno «micropezzi:<lato>» fra le applicate: se Nico
   * annulla, non torna). Solo i pezzi intatti della scansione si toccano: confermati, raggruppati o ritoccati restano.
   */
  private pulisciMicropezzi () {
    const r = this.regoleMicro, s = this.sup, pezzi = this.pezziVeri()
    if (!(r.lato > 0) || !s || pezzi.length < 2 || this.applicate.has(`micropezzi:${r.lato}`)) return
    const nt = s.nt, pz = new Int32Array(nt).fill(-1)
    pezzi.forEach((z, i) => { for (let t = 0; t < nt; t++) if (z.f[t]) pz[t] = i })
    const z0 = { formato: 'zone-colore/1' as const, triangoli: nt, zone: [], confermate: [...this.confermate], insiemi: this.insiemiVivi() }
    const bloccati = new Set(pezzi.flatMap((z, i) => pezzoIntatto(z, z0) ? [] : [i]))
    const { area, altezza } = misure(this.vista.triangoli)
    const e = unisciMicropezzi(pz, viciniPerLato(s), area, altezza, bloccati, r)
    this.applicate.add(`micropezzi:${r.lato}`)
    if (!e.triangoliSpostati) { this.salvaPresto(); return }
    // si spostano solo i triangoli cambiati (fra pezzi intatti): un pezzo bloccato resta identico
    const toccati = new Set<number>()
    for (let t = 0; t < nt; t++) if (e.pezzo[t] !== pz[t]) { pezzi[pz[t]].f[t] = 0; pezzi[e.pezzo[t]].f[t] = 1; toccati.add(pz[t]); toccati.add(e.pezzo[t]) }
    const vuoti = new Set<string>()
    for (const i of toccati) { const z = pezzi[i]; z.n = conta(z.f); z.facce = impacchetta(z.f); if (!z.n) vuoti.add(z.id) }
    if (vuoti.size) this.zone = this.zone.filter((z) => !vuoti.has(z.id))
    this.cambiaZone()
    this.avvisa(`Micropezzi: ${e.isoleUnite.toLocaleString('it')} schegge sotto ${(r.lato * altezza * 100).toLocaleString('it', { maximumFractionDigits: 1 })} cm unite al pezzo vicino${vuoti.size ? `, ${vuoti.size} pezzi minuscoli spariti` : ''}. «↶ Annulla» per tornare indietro.`, true)
  }

  /** Le regole dei micropezzi sono lette (prima di entrare nella fase la prima volta). */
  pronteRegole () { return this.regoleLette }

  /** Pezzi ⇄ Strumenti: la stessa fase, due modi di guardarla; i dati sono gli stessi. */
  cambiaSchermata (s: Schermata) {
    if (s === this.schermataOra) return
    this.schermataOra = s; localStorage.setItem(CHIAVE_SCHERMATA, s)
    this.esploso.evidenzia(null); this.strati.anello(null, 0, false)
    if (s === 'pezzi') { this.strumento = 'scegli'; if (!this.accesi) this.accesi = new Set() } else {
      // negli Strumenti «🧩 Componi» resta acceso solo se ci sono pezzi accesi; il gruppo aperto si chiude (è già salvato)
      if (this.strumento === 'scegli') this.strumento = 'colore'
      if (this.aperto) { this.aperto = null; this.membri.clear(); this.accesi = null } else if (this.accesi && !this.accesi.size) this.accesi = null
    }
    this.portaAttrezzi(); this.disegnaZone(); this.nascondi(); this.pannello(); this.suSchermata()
    if (s === 'pezzi') this.inquadraPezzi(true)
  }

  /** Raggio, palette del colore e scansione stanno nella schermata aperta. */
  private portaAttrezzi () {
    const qui = this.schermataOra === 'pezzi'
    for (const { el, segno } of this.posti) {
      if (qui) this.$(el.id === 'rigaScansione' ? 'postoScansione' : 'postoRifinisci').append(el); else segno.after(el)
    }
  }

  /** Entrando nei pezzi la camera abbraccia sagoma e caselle (una volta per modello, o a richiesta). */
  private inquadraPezzi (sempre = false) {
    if (!this.pezziAttivi || !this.esploso.attivo || (!sempre && this.inquadrato === this.codice)) return
    this.inquadrato = this.codice; this.vista.inquadra(this.esploso.riquadro())
  }

  /** L'unità di ogni pezzo: il gruppo salvato (chiuso, o aperto per i suoi pezzi di partenza) o il pezzo da solo. */
  private unitaDi (): Map<string, string> {
    const m = new Map<string, string>()
    for (const g of this.insiemiVivi()) for (const p of g.pezzi) if (g.id !== this.aperto || this.membri.has(p)) m.set(p, g.id)
    for (const p of this.membri) if (this.aperto && !m.has(p) && this.zone.some((z) => z.id === p)) m.set(p, this.aperto)
    return m
  }

  /** Il pezzo sotto il puntatore in luce, nella vista e nell'elenco (acceso = solo lui, staccato = la sua unità). */
  private sopraPuntatore (e: PointerEvent) {
    if (!this.pezziAttivi || this.strumento !== 'scegli') return
    const u = this.esploso.sotto(this.vista.raggio(e)), k = u ? (this.accesi?.has(u.pezzo) ? u.pezzo : u.unita) : null
    this.esploso.evidenzia(k); this.elenco.evidenzia(k)
    this.vista.tela.style.cursor = k ? 'pointer' : ''
  }

  /** Clic su un pezzo: si accende (torna al suo posto) o si spegne; un pezzo di un gruppo chiuso apre il gruppo. */
  private accendiPezzo (id: string) {
    const g = this.insiemiVivi().find((x) => x.pezzi.includes(id))
    if (g && g.id !== this.aperto) { this.apriGruppo(g.id); return }
    if (!this.accesi) this.accesi = new Set()
    const on = !this.accesi.has(id); if (on) this.accesi.add(id); else this.accesi.delete(id)
    const og = this.aperto ? this.insiemi.find((x) => x.id === this.aperto) : null
    if (og) {
      // il gruppo aperto cambia subito: ciò che accendi entra, ciò che spegni esce
      og.pezzi = on ? [...new Set([...og.pezzi, id])] : og.pezzi.filter((p) => p !== id)
      if (!og.pezzi.length) { this.insiemi = this.insiemi.filter((x) => x !== og); this.aperto = null; this.membri.clear(); this.avvisa(`Il gruppo «${og.nome}» non ha più pezzi: l'ho tolto.`, true) }
      this.salvaPresto()
    }
    this.disegnaZone(); this.pannello()
  }

  /** Un gruppo salvato si apre: i suoi pezzi tornano al loro posto e si possono togliere, aggiungere, rifinire. */
  private apriGruppo (id: string) {
    const g = this.insiemi.find((x) => x.id === id); if (!g) return
    const liberi = this.aperto ? 0 : this.accesi?.size ?? 0
    this.aperto = id; this.membri = new Set(this.insiemiVivi().find((x) => x.id === id)?.pezzi ?? [])
    this.accesi = new Set(this.membri); (this.$('nomeGruppoP') as HTMLInputElement).value = g.nome
    if (liberi) this.avvisa(`I ${liberi} pezzi accesi non erano in un gruppo: sono tornati accanto alla sagoma.`, true)
    this.disegnaZone(); this.pannello()
  }

  /** Tutti i pezzi tornano accanto alla sagoma; il gruppo aperto si chiude (le sue modifiche sono già salvate). */
  private spegniTutti () {
    this.accesi = new Set(); this.aperto = null; this.membri.clear(); (this.$('nomeGruppoP') as HTMLInputElement).value = ''
    this.disegnaZone(); this.pannello()
  }

  /** I pezzi accesi diventano un gruppo col nome scritto, che vola nella sua casella tutto insieme. */
  private salvaGruppo () {
    if (!this.accesi?.size) { this.avvisa('Accendi prima i pezzi del gruppo: clic sui pezzi attorno alla sagoma o nell\'elenco.'); return }
    const el = this.$('nomeGruppoP') as HTMLInputElement, nome = (el.value.trim() || `Gruppo ${this.insiemi.length + 1}`).slice(0, 80)
    const g: Insieme = { id: `g-${Date.now().toString(36)}`, nome, pezzi: [...this.accesi] }
    this.insiemi.push(g); const n = this.accesi.size
    this.accesi = new Set(); el.value = ''
    this.cambiaZone(); this.avvisa(`Gruppo «${nome}» salvato con ${n} pezzi. Clic sul gruppo per riaprirlo e cambiarlo.`, true)
    void this.chiediProposta(g)
  }

  /** Il gruppo sparisce, i suoi pezzi restano liberi. */
  private sciogli (id: string) {
    const g = this.insiemi.find((x) => x.id === id); if (!g) return
    this.insiemi = this.insiemi.filter((x) => x !== g)
    if (this.aperto === id) { this.aperto = null; this.membri.clear(); this.accesi = new Set(); (this.$('nomeGruppoP') as HTMLInputElement).value = '' }
    this.cambiaZone(); this.avvisa(`Gruppo «${g.nome}» sciolto: i pezzi restano.`, true)
  }

  /** I triangoli scelti passano in questo pezzo e lasciano tutti gli altri (un triangolo sta in un pezzo solo). */
  private spostaInPezzo (f: Uint8Array, z: Zona, passi: Passo[]) {
    const n = conta(f)
    for (const a of this.zone) if (a !== z && a.corpo) { let tolti = 0; for (let t = 0; t < f.length; t++) if (f[t] && a.f[t]) { a.f[t] = 0; tolti++ } if (tolti) { a.n = conta(a.f); a.facce = impacchetta(a.f); a.passi = a.passi.concat([{ azione: 'tolti', verso: z.nome, triangoli: tolti }]); if (a.corpo) this.confermate.delete(a.corpo) } }
    for (let t = 0; t < f.length; t++) if (f[t]) z.f[t] = 1
    z.n = conta(z.f); z.facce = impacchetta(z.f); z.passi = z.passi.concat([{ azione: 'messi', triangoli: n }, ...passi])
    if (z.corpo) this.confermate.delete(z.corpo)
    this.zone = this.zone.filter((a) => a.n > 0)
  }

  /** La zona del corpo che aveva più di questi triangoli (per un pezzo nuovo), o quella di riserva. */
  private corpoDi (f: Uint8Array, riserva = 'busto'): string {
    let meglio = riserva, max = 0
    for (const a of this.zone) if (a.corpo) { let k = 0; for (let t = 0; t < f.length; t++) if (f[t] && a.f[t]) k++; if (k > max) { max = k; meglio = a.corpo } }
    return meglio
  }

  private sceltaFatta () { this.storia = []; this.rifare = []; this.scelta?.fill(0); this.vicino = null; this.corrente = null; this.passi = []; this.seme = null; this.origine = null; this.ridisegnaScelta() }

  /** ＋ La scelta azzurra entra nel gruppo acceso, nel pezzo che tocca di più; senza contatti diventa un pezzo acceso. */
  private aggiungiAlGruppo () {
    const s = this.sup; if (!s || !this.scelta) return
    const f = facceDa(s, this.scelta), n = conta(f)
    if (!n) { this.avvisa('Prima prendi i triangoli: pennello, colore, riga o fino ai margini.'); return }
    if (!this.accesi) this.accesi = new Set()
    const accesi = this.zone.filter((z) => this.accesi!.has(z.id)), dove = doveAggiungere(s.sald, s.nv, accesi, f)
    let z = accesi.find((x) => x.id === dove)
    if (!z) {
      const nome = (this.aperto ? this.insiemi.find((g) => g.id === this.aperto)?.nome : (this.$('nomeGruppoP') as HTMLInputElement).value.trim()) || 'pezzo nuovo'
      z = { id: `z-${Date.now().toString(36)}`, nome: accesi.length ? `aggiunta · ${nome}` : nome, materiale: accesi[0]?.materiale ?? 'da taggare', nascosta: false, spenta: false, passi: [], n: 0, facce: '', f: new Uint8Array(f.length), corpo: accesi[0]?.corpo ?? this.corpoDi(f) }
      this.zone.push(z); this.accesi.add(z.id)
      const og = this.aperto ? this.insiemi.find((g) => g.id === this.aperto) : null; if (og) og.pezzi = [...og.pezzi, z.id]
    }
    this.spostaInPezzo(f, z, this.passi); this.sceltaFatta()
    this.cambiaZone(); this.avvisa(`${n.toLocaleString('it')} triangoli in «${z.nome}».`, true)
  }

  /** − La scelta azzurra esce dai pezzi accesi e diventa un pezzo libero, accanto alla sagoma. */
  private togliDalGruppo () {
    const s = this.sup; if (!s || !this.scelta || !this.accesi?.size) return
    const f = facceDa(s, this.scelta), accesi = this.zone.filter((z) => this.accesi!.has(z.id))
    for (let t = 0; t < f.length; t++) if (f[t] && !accesi.some((z) => z.f[t])) f[t] = 0
    const n = conta(f)
    if (!n) { this.avvisa('La scelta azzurra non tocca i pezzi accesi.'); return }
    const da = accesi.reduce((m, z) => { let k = 0; for (let t = 0; t < f.length; t++) if (f[t] && z.f[t]) k++; return k > m.k ? { z, k } : m }, { z: accesi[0], k: -1 }).z
    const z: Zona = { id: `z-${Date.now().toString(36)}`, nome: `staccato da ${da.nome}`.slice(0, 80), materiale: da.materiale, nascosta: false, spenta: false, passi: [], n: 0, facce: '', f: new Uint8Array(f.length), ...(da.corpo ? { corpo: da.corpo } : {}) }
    this.zone.push(z); this.spostaInPezzo(f, z, this.passi); this.sceltaFatta()
    this.cambiaZone(); this.avvisa(`${n.toLocaleString('it')} triangoli staccati: ora sono il pezzo «${z.nome}», accanto alla sagoma.`, true)
  }

  /** L'elenco a sinistra: i gruppi salvati, poi i pezzi liberi (e quelli del gruppo aperto) dall'alto in basso. */
  private elencoPezzi () {
    // un pezzo che sta in un gruppo si vede solo come gruppo (Nico 24/12 16:06); quelli del gruppo aperto sotto di lui
    const vivi = this.insiemiVivi(), inGruppo = new Set(vivi.flatMap((g) => g.pezzi))
    const cima = new Map(this.pezziVeri().map((z) => [z.id, this.esploso.cima(z.id)]))
    const ordina = (l: Zona[]) => l.sort((a, b) => (cima.get(b.id) ?? 0) - (cima.get(a.id) ?? 0) || a.nome.localeCompare(b.nome))
    const riga = (z: Zona) => ({ id: z.id, nome: z.nome, n: z.n, acceso: !!this.accesi?.has(z.id) })
    const liberi = ordina(this.pezziVeri().filter((z) => !inGruppo.has(z.id)))
    const unita = this.unitaDi()
    this.elenco.disegna(vivi.map((g) => ({ id: g.id, nome: g.nome, pezzi: g.pezzi.length, aperto: g.id === this.aperto, ...(g.id === this.aperto ? { figli: ordina(this.zone.filter((z) => g.pezzi.includes(z.id))).map(riga) } : {}) })),
      liberi.map(riga),
      (id) => (this.accesi?.has(id) ? id : unita.get(id) ?? id))
  }

  /** Il pannello a destra dei pezzi: il gruppo che si sta facendo, la rifinitura e la fine della divisione. */
  private pannelloPezzi (nS: number, tutteOk: boolean) {
    const $ = this.$, qui = this.schermataOra === 'pezzi'
    $('pannelloPezzi').hidden = !qui; $('pannelloStrumenti').hidden = qui; $('infoColore').hidden = false
    for (const b of $('schermate').querySelectorAll<HTMLButtonElement>('[data-schermata]')) b.classList.toggle('forte', b.dataset.schermata === this.schermataOra)
    if (!qui) return
    const ci = this.pezziVeri().length > 0, n = this.accesi?.size ?? 0, g = this.aperto ? this.insiemi.find((x) => x.id === this.aperto) : null
    $('infoPezzi').textContent = !this.codice ? 'Apri un modello.' : !ci ? 'Questo modello non è ancora diviso in pezzi: aspetta la scansione, oppure prendi i triangoli col pennello e «＋ Pezzo nuovo».'
      : g ? `Gruppo «${g.nome}» aperto: clic su un pezzo per metterlo o toglierlo. Ogni modifica si salva da sola.`
        : n ? 'Accendi tutti i pezzi della stessa cosa, poi dai un nome e salva il gruppo.'
          : 'Clic su un pezzo (accanto alla sagoma, sulla sagoma o nell\'elenco): torna al suo posto. Accendi i pezzi di una cosa e salvala come gruppo.'
    $('postoScansione').hidden = ci; $('infoColore').hidden = true
    $('riquadroGruppo').hidden = !ci; $('riquadroGruppo').classList.toggle('attivo', !!g || n > 0)
    $('titoloGruppo').textContent = g ? `Gruppo «${g.nome}»` : n ? 'Gruppo nuovo' : 'Nessun pezzo acceso'
    $('contaGruppo').textContent = n ? `${n} ${n === 1 ? 'pezzo acceso' : 'pezzi accesi'}` : ''
    const bs = $('bSalvaGruppo') as HTMLButtonElement; bs.textContent = g ? '✓ Chiudi il gruppo' : '✓ Salva il gruppo'; bs.disabled = !g && !n
    bs.title = g ? 'Le modifiche sono già salvate: il gruppo torna nella sua casella' : 'I pezzi accesi diventano un gruppo e vanno nella loro casella'
    $('bSpegniTutti').hidden = !!g || !n; $('bSciogliGruppo').hidden = !g
    $('propostaGruppo').replaceChildren(...(g ? [this.proposteDi(g)] : []))
    $('contaSceltaP').textContent = nS ? `scelta azzurra: ${nS.toLocaleString('it')} punti` : this.strumento === 'scegli' ? '' : 'Prendi i triangoli: diventano azzurri.'
    const ba = $('bAggiungiAccesi') as HTMLButtonElement; ba.disabled = !nS; ba.textContent = n ? '＋ Aggiungi al gruppo' : '＋ Pezzo nuovo'
    ;($('bTogliAccesi') as HTMLButtonElement).disabled = !nS || !n; ($('bSvuotaP') as HTMLButtonElement).disabled = !nS
    $('rigaRaggio').hidden = A_CLIC.includes(this.strumento)
    $('fineDivisione').hidden = !ci
    $('statoDivisione').textContent = tutteOk ? '✓ Divisione finita' : `${this.insiemiVivi().length} gruppi · ${this.pezziVeri().length} pezzi`
    const bf = $('bFineDivisione') as HTMLButtonElement; bf.textContent = tutteOk ? '↺ Riapri la divisione' : '✓ Divisione finita'
  }

  private elencoZone () {
    const ul = this.$('zone'), visibili = this.zone.filter((z) => !this.corpo || z.corpo === this.corpo)
    ul.replaceChildren(...visibili.map((z, i) => {
      const li = document.createElement('li'), b = (t: string, tit: string, f: () => void, on = false) => { const x = document.createElement('button'); x.type = 'button'; x.textContent = t; x.title = tit; x.classList.toggle('forte', on); x.addEventListener('click', f); return x }
      const nome = document.createElement('input'); nome.type = 'text'; nome.value = z.nome; nome.title = 'Nome: scrivi e premi Invio'
      nome.addEventListener('change', () => { const t = nome.value.trim(); if (t) { z.nome = t; this.salvaPresto() } else nome.value = z.nome })
      const mat = document.createElement('select'); mat.title = 'Materiale'; mat.replaceChildren(...MATERIALI.map((m) => new Option(m, m, false, m === z.materiale)))
      mat.addEventListener('change', () => { z.materiale = mat.value as Materiale; this.cambiaZone() })
      const c = document.createElement('i'); c.style.background = esa(this.corpo ? COLORI_PEZZI[i % COLORI_PEZZI.length] : COLORE_MATERIALE[z.materiale])
      const n = document.createElement('small'); n.textContent = z.n.toLocaleString('it')
      const tasti = document.createElement('span'); tasti.className = 'tasti'
      li.append(b(z.spenta ? '○' : '●', 'Colore della zona acceso o spento', () => { z.spenta = !z.spenta; this.cambiaZone() }, !z.spenta), c, nome, n, mat, tasti)
      n.textContent = `${z.n.toLocaleString('it')} tri`
      // gruppo e tag: si classifica già qui (Nico 21/12 06:41)
      const gr = document.createElement('select'); gr.title = 'Gruppo del pezzo'; gr.replaceChildren(new Option('— gruppo', ''), ...GRUPPI.map((g) => new Option(g, g, false, g === z.gruppo)))
      gr.addEventListener('change', () => { if (gr.value) z.gruppo = gr.value as Gruppo; else delete z.gruppo; this.salvaPresto() })
      const tg = document.createElement('input'); tg.type = 'text'; tg.placeholder = 'tag, separati da virgola'; tg.value = (z.tag ?? []).join(', '); tg.title = 'Tag del pezzo: scrivi e premi Invio'
      tg.addEventListener('change', () => { const l = [...new Set(tg.value.split(',').map((x) => x.trim()).filter((x) => x && x.length <= 30))].slice(0, 20); if (l.length) z.tag = l; else delete z.tag; tg.value = l.join(', '); this.salvaPresto() })
      const cl = document.createElement('span'); cl.className = 'classifica'; cl.append(gr, tg)
      if (z.corpo) li.append(cl)
      tasti.append(...(z.corpo ? [b('⤵', 'Metti qui i triangoli della scelta azzurra (li toglie agli altri pezzi)', () => this.mettiInPezzo(z))] : []), b('⊕', 'Unisci: premi qui, poi sullo stesso pulsante di un\'altra zona', () => this.unisci(z), this.daUnire === z.id),
        b(z.nascosta ? '🚫' : '👁', z.nascosta ? 'Rimetti la zona nel modello' : 'Fa sparire la zona dal modello (per vedere sotto)', () => { z.nascosta = !z.nascosta; this.cambiaZone() }, z.nascosta),
        b('↩', 'Riprendi nella scelta azzurra (per allargarla o stringerla e registrarla di nuovo)', () => this.riprendi(z)),
        b('✕', 'Togli la zona', () => { this.zone = this.zone.filter((x) => x !== z); this.cambiaZone() }))
      return li
    }))
    if (!visibili.length) { const p = document.createElement('li'); p.className = 'tenue'; p.textContent = this.corpo ? 'Nessun pezzo in questa zona: prendi i triangoli e «✓ Registra».' : 'Nessuna zona registrata.'; ul.append(p) }
  }

  /** I gruppi composti coi soli pezzi che esistono ancora (un pezzo tolto esce dal suo gruppo; un gruppo vuoto sparisce). */
  private insiemiVivi (): Insieme[] {
    const ids = new Set(this.zone.map((z) => z.id))
    return this.insiemi.map((g) => ({ ...g, pezzi: g.pezzi.filter((p) => ids.has(p)) })).filter((g) => g.pezzi.length)
  }

  private inGruppo (): Set<string> { return new Set(this.insiemi.flatMap((g) => g.pezzi)) }

  /** Clic su un pezzo mentre si compone: si accende o si spegne (quelli già in un gruppo non si prendono). */
  private accendi (tri: number) {
    const inGruppo = this.inGruppo()
    const z = this.zone.find((q) => q.f[tri] && !inGruppo.has(q.id) && (!this.corpo || q.corpo === this.corpo))
    if (!z || !this.accesi) return
    if (this.accesi.has(z.id)) this.accesi.delete(z.id); else this.accesi.add(z.id)
    this.disegnaZone(); this.pannello()
  }

  /** «Fai gruppo»: i pezzi accesi diventano un gruppo col nome scritto; i pezzi restano, il gruppo si riapre. */
  private faiGruppo () {
    if (!this.accesi?.size) { this.avvisa('Accendi prima qualche pezzo: clic sul modello in «🧩 Componi».'); return }
    const el = this.$('nomeGruppo') as HTMLInputElement, nome = el.value.trim() || `Gruppo ${this.insiemi.length + 1}`
    this.insiemi.push({ id: `g-${Date.now().toString(36)}`, nome: nome.slice(0, 80), pezzi: [...this.accesi] })
    const n = this.accesi.size; this.accesi = new Set(); el.value = ''
    this.cambiaZone(); this.avvisa(`Gruppo «${nome}» fatto con ${n} pezzi. Accendi i prossimi, o «🧩 Componi» per uscire.`, true)
    void this.chiediProposta(this.insiemi[this.insiemi.length - 1])
  }

  /** Il riconoscitore guarda solo il gruppo e propone che cos'è (lavoro gruppo/1); la proposta arriva da sola. */
  private async chiediProposta (g: Insieme) {
    const codice = this.codice; if (!codice) return
    const nt = this.vista.triangoli.length / 9, f = new Uint8Array(nt)
    for (const z of this.zone) if (g.pezzi.includes(z.id)) for (let t = 0; t < nt; t++) if (z.f[t]) f[t] = 1
    const r = await this.chiama(() => window.banco.gruppo(codice, g.nome, byteInTesto(f), nt))
    if (!r || codice !== this.codice) return
    g.lavoro = r.lavoro; delete g.proposta; this.salvaPresto(); this.pannello(); this.seguiProposte()
  }

  private timerProposte = 0
  /** Ogni 10 s guarda se il riconoscitore ha risposto per i gruppi in attesa (al massimo 30 minuti). */
  private seguiProposte (giro = 0) {
    clearTimeout(this.timerProposte)
    const codice = this.codice, attesa = this.insiemi.filter((g) => g.lavoro && !g.proposta && !g.tipo)
    if (!codice || !attesa.length || giro > 180) return
    this.timerProposte = window.setTimeout(async () => {
      for (const g of attesa) {
        const r = await this.chiama(() => window.banco.esitoGruppo(codice, g.lavoro!))
        if (codice !== this.codice) return
        if (r === null) { delete g.lavoro; this.salvaPresto(); continue }   // errore del riconoscitore: si può richiedere
        if (r.proposta) { g.proposta = r.proposta; this.salvaPresto() }
      }
      this.pannello(); this.seguiProposte(giro + 1)
    }, giro ? 10_000 : 3_000)
  }

  /** ↺ Riapri: i pezzi del gruppo tornano accesi per cambiarli; il gruppo si rifà con «Fai gruppo». */
  private riapri (g: Insieme) {
    this.insiemi = this.insiemi.filter((x) => x !== g)
    this.accesi = new Set(g.pezzi); (this.$('nomeGruppo') as HTMLInputElement).value = g.nome
    this.cambiaZone()
  }

  private elencoInsiemi () {
    const ul = this.$('insiemi'), nomi = new Map(this.zone.map((z) => [z.id, z.nome]))
    ul.replaceChildren(...this.insiemiVivi().map((g) => {
      const li = document.createElement('li'), t = document.createElement('span'), n = document.createElement('small')
      t.textContent = g.nome; n.textContent = `${g.pezzi.length} pezzi`; n.title = g.pezzi.map((p) => nomi.get(p)).join(', ')
      const b = (x: string, tit: string, f: () => void) => { const e = document.createElement('button'); e.type = 'button'; e.textContent = x; e.title = tit; e.addEventListener('click', f); return e }
      const orig = this.insiemi.find((x) => x.id === g.id)!
      li.append(t, n, b('↺', 'Riapri: i suoi pezzi tornano accesi per cambiarli', () => this.riapri(orig)), b('✕', 'Sciogli il gruppo (i pezzi restano)', () => { this.insiemi = this.insiemi.filter((x) => x !== orig); this.cambiaZone() }))
      li.append(this.proposteDi(orig))
      return li
    }))
  }

  /** Le proposte del riconoscitore per un gruppo: che cos'è (✓ per sceglierlo) e i colori principali; il tipo scelto non lo tocca più nessuna analisi. */
  private proposteDi (orig: Insieme): HTMLElement {
    const b = (x: string, tit: string, f: () => void) => { const e = document.createElement('button'); e.type = 'button'; e.textContent = x; e.title = tit; e.addEventListener('click', f); return e }
    const dopo = () => { this.salvaPresto(); this.pannello() }
    const pr = document.createElement('div'); pr.className = 'proposte'
    if (orig.tipo) pr.append(b(`✓ ${orig.tipo.replace(/_/g, ' ')}`, 'Tipo scelto da te: clic per tornare alle proposte', () => { delete orig.tipo; dopo() }))
    else if (orig.proposta) {
      if (orig.proposta.non_so) { const q = document.createElement('small'); q.className = 'tenue'; q.textContent = '🔍 il riconoscitore non sa dire cos\'è; forse:'; pr.append(q) }
      for (const x of orig.proposta.tipi) pr.append(b(`${x.tipo.replace(/_/g, ' ')} ${Math.round(x.sicurezza * 100)}%`, 'Proposta del riconoscitore: clic per sceglierla', () => { orig.tipo = x.tipo; dopo() }))
    } else if (orig.lavoro) { const q = document.createElement('small'); q.className = 'tenue'; q.textContent = '🔍 il riconoscitore guarda il gruppo…'; pr.append(q) }
    else pr.append(b('🔍 Chiedi cos\'è', 'Il riconoscitore guarda solo questo gruppo e propone che cos\'è', () => void this.chiediProposta(orig)))
    for (const c of orig.proposta?.colori ?? []) { const q = document.createElement('i'); q.className = 'tinta'; q.style.background = c.rgb; q.title = `${c.rgb} · ${Math.round(c.quota * 100)}%`; pr.append(q) }
    return pr
  }

  private unisci (z: Zona) {
    const a = this.zone.find((x) => x.id === this.daUnire)
    if (!a || a === z) { this.daUnire = a === z ? null : z.id; if (this.daUnire) this.avvisa('Ora premi ⊕ sulla zona da unire a questa.', true); this.pannello(); return }
    for (let t = 0; t < a.f.length; t++) if (z.f[t]) a.f[t] = 1
    a.n = conta(a.f); a.facce = impacchetta(a.f); a.passi = a.passi.concat([{ azione: 'unione', con: z.nome }])
    this.zone = this.zone.filter((x) => x !== z); this.daUnire = null; this.cambiaZone(); this.avvisa(`«${z.nome}» unita a «${a.nome}».`, true)
  }

  private riprendi (z: Zona) {
    if (!this.sup || !this.scelta) return
    this.passo(this.scelta.slice(), 'riprendi', `Ripresa «${z.nome}»`); const p = puntiDa(this.sup, z.f)
    for (let v = 0; v < p.length; v++) if (p[v]) this.scelta[v] = 1
    this.passi = z.passi.slice(); (this.$('nomeNuovo') as HTMLInputElement).value = z.nome; (this.$('materialeNuovo') as HTMLSelectElement).value = z.materiale
    this.zone = this.zone.filter((x) => x !== z); this.ridisegnaScelta(); this.cambiaZone()
  }

  /** Palette a*b* centrata sul colore scelto (cerchio = raggio), puntini = colori del modello vicini in luminosità. */
  private palette () {
    const cv = this.$('palette') as HTMLCanvasElement, lb = this.$('luminosita') as HTMLCanvasElement, s = this.seme!, H = this.scala(), W = cv.width, g = cv.getContext('2d')!, im = g.createImageData(W, W)
    for (let y = 0; y < W; y += 2) for (let x = 0; x < W; x += 2) {
      const [r, gg, bb] = labInRgb([s[0], s[1] + (x / W * 2 - 1) * H, s[2] - (y / W * 2 - 1) * H])
      for (let dy = 0; dy < 2; dy++) for (let dx = 0; dx < 2; dx++) { const o = ((y + dy) * W + x + dx) * 4; im.data[o] = r; im.data[o + 1] = gg; im.data[o + 2] = bb; im.data[o + 3] = 255 }
    }
    g.putImageData(im, 0, 0)
    const L = this.L; if (L) { const k = Math.max(1, Math.floor(L.length / 3 / 4000)), banda = Math.max(this.tol, 6)
      for (let v = 0; v < L.length / 3; v += k) { if (Math.abs(L[v * 3] - s[0]) > banda) continue; const x = ((L[v * 3 + 1] - s[1]) / H + 1) / 2 * W, y = (1 - (L[v * 3 + 2] - s[2]) / H) / 2 * W; g.fillStyle = L[v * 3] > 55 ? 'rgba(0,0,0,.55)' : 'rgba(255,255,255,.7)'; g.fillRect(x - 1, y - 1, 2, 2) } }
    g.lineWidth = 2; g.strokeStyle = '#fff'; g.beginPath(); g.arc(W / 2, W / 2, this.tol / H * W / 2, 0, Math.PI * 2); g.stroke()
    const h = lb.height, gl = lb.getContext('2d')!
    for (let y = 0; y < h; y++) { gl.fillStyle = cssLab([100 - y / h * 100, s[1], s[2]]); gl.fillRect(0, y, lb.width, 1) }
    gl.strokeStyle = '#fff'; gl.lineWidth = 2; const y0 = (100 - (s[0] + this.tol)) / 100 * h, y1 = (100 - (s[0] - this.tol)) / 100 * h; gl.strokeRect(1, y0, lb.width - 2, y1 - y0)
  }
}
