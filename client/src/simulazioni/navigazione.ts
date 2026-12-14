// Il PANNELLO DI NAVIGAZIONE a sigillo: l'albero delle schermate e la forma delle raggiere (Nico, 13/12/2026).
// Primo giro: Storia, Officina, Tavolo (restano sempre). Ogni voce può portarsi dietro un sottogruppo nel giro dopo,
// fino a 5 giri. Albero e forma si plasmano dal programma (modo Plasma) e si salvano con versioni e Annulla;
// la pagina li disegna così come sono. SIMULAZIONE: va nel back quando Nico approva il sigillo.

import { simula, Errore, type Banco } from './catalogo.ts'
import type { FormaRaggiere, Navigazione, Schermata, VoceNavigazione } from '../../../condiviso/tipi.ts'

export const GIRI = 5
const VOCI_PER_GIRO = 12
const FISSE = ['storia', 'officina', 'tavolo'] // decise da Nico: non si tolgono

// L'albero dello scheletro su Penpot e della mappa di progetto (Nico, 14/12/2026): ogni voce ha un id fisso,
// che non cambia se Nico la rinomina; cosa c'è in ogni pagina lo dice pagine.ts.
const v = (id: string, nome: string, icona: string, figli: VoceNavigazione[] = []): VoceNavigazione => ({ id, nome, icona, figli })
export const ALBERO_BASE: VoceNavigazione[] = [
  // Storia: l'ambiente dove nasce la trama, dal breve al generico.
  // le icone sono i codici della legenda delle icone di NG (14/12/2026)
  v('storia', 'Storia', 'gi-0507', [v('storia-trama', 'Trama', 'gi-3361'), v('storia-quest', 'Quest', 'gi-0950')]),
  v('officina', 'Officina', 'gi-3770', [
    v('officina-mondo', 'Mappa del mondo', 'gi-1691', [v('officina-atlante', 'Atlante', 'gi-4080'), v('officina-zona', 'Zona', 'gi-3959'), v('officina-luogo', 'Luogo', 'gi-2815')]),
    v('officina-editor', 'Editor', 'gi-2880', [v('officina-manichini', 'Manichini', 'gi-0485'), v('officina-suono', 'Suono', 'gi-3349'), v('officina-effetti', 'Effetti grafici', 'gi-3341')]),
    v('officina-glifo', 'Glifo', 'gi-2423'), v('officina-bacheca', 'Bacheca', 'gi-0232'), v('officina-scena', 'Scena', 'gi-3708'),
    v('officina-scontri', 'Scontri', 'gi-1040'), v('officina-giocatori', 'Giocatori', 'gi-3970'),
  ]),
  v('tavolo', 'Tavolo', 'gi-3012', [
    v('tavolo-mappa', 'Mappa', 'gi-1691'), v('tavolo-glifo', 'Glifo', 'gi-2423'), v('tavolo-bacheca', 'Bacheca', 'gi-0232'),
    v('tavolo-scena', 'Scena', 'gi-3708'), v('tavolo-scontri', 'Scontri', 'gi-1040'), v('tavolo-giocatori', 'Giocatori', 'gi-3970'),
  ]),
]
// compatta fino a 5 giri: le fasce si assottigliano andando in fuori
export const FORMA_BASE: FormaRaggiere = { sigillo: { raggio: 42, x: 46, y: 46, attivazione: 72 }, spessori: [56, 50, 46, 42, 40], pesoAperta: 2.4, da: -4, a: 94, stacco: 2 }

const tra = (x: unknown, min: number, max: number, base: number, passo = 1) => {
  const n = Number(x)
  return Number.isFinite(n) ? Math.max(min, Math.min(max, Math.round(n / passo) * passo)) : base
}

type Versione = { albero: VoceNavigazione[]; forma: FormaRaggiere }
const versioni = async (banco: Banco) => ((await banco.leggi('navigazione')) as Versione[] | null) ?? []

/** Il pannello com'è adesso: l'ultima versione salvata, o quello di base. */
export async function leggiNavigazione(banco: Banco): Promise<Navigazione> {
  const v = await versioni(banco), u = v.at(-1)
  return u ? { versione: v.length, albero: u.albero, forma: formaValida(u.forma) } : { versione: 0, albero: ALBERO_BASE, forma: FORMA_BASE }
}

/** Tutti gli id dell'albero, a ogni giro. */
export function idSchermate(albero: VoceNavigazione[]): Schermata[] {
  return albero.flatMap((v) => [v.id, ...idSchermate(v.figli)])
}

/** Il controllo di una schermata che arriva dall'interfaccia: deve stare nell'albero. */
export async function schermataValida(banco: Banco, x: unknown): Promise<Schermata> {
  if (typeof x !== 'string' || !idSchermate((await leggiNavigazione(banco)).albero).includes(x)) throw new Errore('Schermata sconosciuta')
  return x
}

const ridotto = (t: string) => t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 30) || 'voce'

/** Il controllo dell'albero: nomi e simboli puliti, id unici (un id nuovo o sbagliato si rifà dal nome), 5 giri al massimo. */
export function alberoValido(x: unknown): VoceNavigazione[] {
  const usati = new Set<string>()
  const giro = (voci: unknown, livello: number): VoceNavigazione[] => {
    if (!Array.isArray(voci)) throw new Errore('Albero non valido')
    if (voci.length > VOCI_PER_GIRO) throw new Errore(`Al massimo ${VOCI_PER_GIRO} voci per giro`)
    if (voci.length && livello >= GIRI) throw new Errore(`Al massimo ${GIRI} giri`)
    return voci.map((v) => {
      const o = (v ?? {}) as Record<string, unknown>
      const nome = typeof o.nome === 'string' ? o.nome.trim().slice(0, 30) : ''
      if (!nome) throw new Errore('Una voce senza nome')
      let id = typeof o.id === 'string' && /^[a-z][a-z0-9-]{0,39}$/.test(o.id) && !usati.has(o.id) ? o.id : ridotto(nome)
      if (!/^[a-z]/.test(id)) id = 'v-' + id
      for (let n = 2, base = id; usati.has(id); n++) id = `${base}-${n}`
      usati.add(id)
      const icona = typeof o.icona === 'string' ? o.icona.trim().slice(0, 8) : ''
      return { id, nome, ...(icona ? { icona } : {}), figli: giro(o.figli ?? [], livello + 1) }
    })
  }
  const albero = giro(x, 0)
  if (!FISSE.every((f) => albero.some((v) => v.id === f))) throw new Errore('Storia, Officina e Tavolo restano nel primo giro')
  return albero
}

/** Il controllo della forma: misure tenute dentro limiti sensati, sempre 5 giri (le forme salvate prima del
 *  sigillo plasmabile prendono quello di base). */
export function formaValida(x: unknown): FormaRaggiere {
  const o = (x ?? {}) as Record<string, unknown>
  const sp = Array.isArray(o.spessori) ? o.spessori : []
  const da = tra(o.da, -30, 60, FORMA_BASE.da)
  const sg = (o.sigillo ?? {}) as Record<string, unknown>, raggio = tra(sg.raggio, 30, 260, FORMA_BASE.sigillo.raggio)
  return {
    // il centro può uscire dallo schermo, ma almeno 30 px di cera restano visibili in ogni direzione
    sigillo: { raggio, x: tra(sg.x, 30 - raggio, 200, FORMA_BASE.sigillo.x), y: tra(sg.y, 30 - raggio, 200, FORMA_BASE.sigillo.y),
      // l'area di apertura al passaggio del mouse: mai più piccola del sigillo
      attivazione: tra(sg.attivazione, raggio, raggio + 400, raggio + 30) },
    spessori: Array.from({ length: GIRI }, (_, i) => tra(sp[i], 28, 120, FORMA_BASE.spessori[i])),
    pesoAperta: tra(o.pesoAperta, 1, 5, FORMA_BASE.pesoAperta, 0.1),
    da, a: tra(o.a, da + 30, 120, Math.max(da + 30, FORMA_BASE.a)),
    stacco: tra(o.stacco, 0, 12, FORMA_BASE.stacco),
  }
}

async function scrivi(banco: Banco, albero: VoceNavigazione[], forma: FormaRaggiere): Promise<Navigazione> {
  const v = [...await versioni(banco), { albero, forma }]
  await banco.scrivi('navigazione', v)
  return { versione: v.length, albero, forma }
}

simula({
  nome: 'navigazione.leggi', area: 'Navigazione', descrizione: 'Il pannello a sigillo: albero delle schermate e forma delle raggiere',
  esegui: (banco) => leggiNavigazione(banco),
})

simula({
  nome: 'navigazione.salva', area: 'Navigazione', descrizione: 'Salva albero e/o forma delle raggiere come versione nuova',
  esegui: async (banco, d) => {
    const x = (d ?? {}) as { albero?: unknown; forma?: unknown }
    const ora = await leggiNavigazione(banco)
    return scrivi(banco, x.albero === undefined ? ora.albero : alberoValido(x.albero), x.forma === undefined ? ora.forma : formaValida(x.forma))
  },
})

simula({
  nome: 'navigazione.annulla', area: 'Navigazione', descrizione: 'Torna alla versione di prima del pannello a sigillo (la rimette come versione nuova)',
  esegui: async (banco) => {
    const v = await versioni(banco)
    if (!v.length) throw new Errore('Non c\'è una versione di prima')
    // dalla prima versione salvata si torna a quella di base
    const prima = v.at(-2) ?? { albero: ALBERO_BASE, forma: FORMA_BASE }
    return scrivi(banco, prima.albero, prima.forma)
  },
})
